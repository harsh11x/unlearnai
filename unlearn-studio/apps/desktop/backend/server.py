"""
Unlearn Studio — Python ML Backend
Communicates with Electron via JSON-RPC over stdio.
All heavy compute (model loading, training, unlearning) happens here.
"""

import sys
import json
import os
import traceback
import threading
import time
import signal

# Add backend dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ── Resilient imports ────────────────────────────────────────────────────────
# torch is a hard dependency for model loading/unlearning, but if it (or any
# other engine dependency) is missing the backend must STILL start and report
# ready — otherwise the Electron UI hangs in "Waiting for Python backend..."
# forever with no hint about what is wrong. Import failures are captured and
# surfaced via system_info + clear RPC errors instead of killing the process.
_IMPORT_ERRORS = []


def _try_import(module_name: str):
    try:
        return __import__(module_name)
    except Exception as e:  # ImportError and anything else at import time
        _IMPORT_ERRORS.append(f"{module_name}: {type(e).__name__}: {e}")
        return None


_model_loader_mod = _try_import("model_loader")
_weight_analyzer_mod = _try_import("weight_analyzer")
_unlearn_engine_mod = _try_import("unlearn_engine")
_eval_engine_mod = _try_import("eval_engine")
_device_manager_mod = _try_import("device_manager")
_weight_editor_mod = _try_import("weight_editor")
_node_editor_mod = _try_import("node_editor")


class Backend:
    def __init__(self):
        self.model_loader = _model_loader_mod.ModelLoader() if _model_loader_mod else None
        self.weight_analyzer = _weight_analyzer_mod.WeightAnalyzer() if _weight_analyzer_mod else None
        self.unlearn_engine = _unlearn_engine_mod.UnlearnEngine() if _unlearn_engine_mod else None
        self.eval_engine = _eval_engine_mod.EvalEngine() if _eval_engine_mod else None
        self.device_manager = _device_manager_mod.DeviceManager() if _device_manager_mod else None
        self.current_model = None
        self.current_metadata = None
        # Gives quantized (GGUF) models real statistics, heatmaps and weight
        # surgery without materializing the whole model in RAM.
        self.weight_editor = (
            _weight_editor_mod.GGUFWeightEditor(self.model_loader)
            if _weight_editor_mod and self.model_loader else None
        )
        # Model-agnostic tensor surgery: live state dicts and quantized GGUF
        # both go through here, so node deletion has one real implementation.
        self.node_editor = (
            _node_editor_mod.NodeEditor()
            if _node_editor_mod else None
        )
        self.last_surgery_job = None
        self.retrain_jobs = {}

    def _missing_dep_error(self, what: str) -> dict:
        missing = "; ".join(_IMPORT_ERRORS) if _IMPORT_ERRORS else "unknown import failure"
        return {
            "error": (
                f"Backend cannot {what} because required Python packages failed to import. "
                f"Details: {missing}. Fix: install them for the Python interpreter shown in "
                "the Backend settings, e.g. python3 -m pip install torch safetensors psutil"
            ),
            "missing_dependencies": True,
        }

    def handle(self, method: str, params: dict) -> dict:
        """Route a JSON-RPC method call to the appropriate handler."""
        try:
            handler = getattr(self, f"_{method.replace('.', '_')}", None)
            if handler is None:
                return {"error": f"Unknown method: {method}"}
            return {"result": handler(**params)}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}\n{traceback.format_exc()}"}

    # ── Device Info ──

    def _device_info(self) -> dict:
        if self.device_manager is None:
            return self._missing_dep_error("report device info")
        return self.device_manager.get_info()

    def _device_monitor(self) -> dict:
        if self.device_manager is None:
            return self._missing_dep_error("monitor the device")
        return self.device_manager.get_usage()

    def _device_preference(self, device: str = "auto") -> dict:
        """Pin the compute device (auto | cpu | mps | cuda) for this session.

        Honoured only when the hardware supports it, so asking for cuda on a
        Mac quietly lands on cpu instead of failing every later tensor op.
        """
        if self.device_manager is None:
            return self._missing_dep_error("change the compute device")
        return self.device_manager.set_preference(device)

    # ── Model Loading ──

    def _model_load(self, path: str) -> dict:
        """Load a model from a file path. Returns metadata about the model."""
        if self.model_loader is None:
            return self._missing_dep_error("load models")
        if not path or not os.path.exists(path):
            return {
                "error": f"File not found: {path}",
                "file_not_found": True,
            }
        if os.path.isdir(path):
            self.current_model, self.current_metadata = self.model_loader.load_folder(path)
        else:
            self.current_model, self.current_metadata = self.model_loader.load(path)
        # Point both editors at the new file (clears any prior edits).
        if self.weight_editor is not None:
            self.weight_editor.attach(self.model_loader)
        self._attach_node_editor()
        self.last_surgery_job = None
        return self.current_metadata

    def _model_load_folder(self, path: str) -> dict:
        """Load a model from a HuggingFace-style directory."""
        if self.model_loader is None:
            return self._missing_dep_error("load models")
        if not path or not os.path.isdir(path):
            return {
                "error": f"Folder not found: {path}",
                "file_not_found": True,
            }
        self.current_model, self.current_metadata = self.model_loader.load_folder(path)
        # A folder load must also clear a previous GGUF attachment; otherwise
        # stats and imports keep pointing at the file that was open before.
        if self.weight_editor is not None:
            self.weight_editor.attach(self.model_loader)
        self._attach_node_editor()
        self.last_surgery_job = None
        return self.current_metadata

    def _attach_node_editor(self):
        """Give the node editor the live weights, or the GGUF stream editor."""
        if self.node_editor is None:
            return
        gguf = (
            self.weight_editor
            if self._is_metadata_only_model() and self.weight_editor is not None
            else None
        )
        self.node_editor.attach(self.current_model, self.current_metadata, gguf)

    def _model_layers(self) -> dict:
        """Get structured layer information for the loaded model."""
        if self.weight_analyzer is None:
            return self._missing_dep_error("analyze layers")
        if self.current_model is None:
            # GGUF and other metadata-only formats still expose their full
            # structure via precomputed header info (see model_loader).
            if self._is_metadata_only_model():
                return {"layers": self.current_metadata.get("layers", [])}
            return {"error": "No model loaded"}
        return {"layers": self.weight_analyzer.get_layers(self.current_model)}

    def _model_summary(self) -> dict:
        """Get a full model summary with parameter counts per component."""
        if self.weight_analyzer is None:
            return self._missing_dep_error("summarize the model")
        if self.current_model is None:
            if self._is_metadata_only_model():
                return self.current_metadata.get("summary", {})
            return {"error": "No model loaded"}
        return self.weight_analyzer.get_summary(self.current_model)

    def _is_metadata_only_model(self) -> bool:
        """True when a GGUF-style model is loaded: no live tensors, but header
        structure (layers/tensors/summary) was precomputed at load time."""
        return (
            self.current_metadata is not None
            and self.current_metadata.get("trainable") is False
            and "layers" in self.current_metadata
        )

    # ── Weight Analysis ──

    def _weight_stats(self, tensor_name: str) -> dict:
        """
        Statistical summary of a tensor.

        For a GGUF model the weights are dequantized on demand and the real
        statistics are returned — the same numbers a Safetensors model would
        report, just computed in streaming chunks.
        """
        definition = (self.current_metadata or {}).get("format") == "python"
        if definition:
            return {
                "error": (
                    "This file is a Python model definition. It contains code, not "
                    "numeric weights, so there are no tensor statistics to show. "
                    "Load the saved .safetensors/.pt checkpoint to inspect weights."
                ),
                "python_definition": True,
            }
        if self._is_metadata_only_model() and self.weight_editor is not None:
            result = self.weight_editor.stats(tensor_name)
            if "error" not in result:
                return result
            # Fall through only for a genuine error, so the caller still sees
            # the specific reason (unsupported quant type, missing tensor, …).
            return result
        if self.weight_analyzer is None:
            return self._missing_dep_error("compute weight statistics")
        if self.current_model is None:
            return {"error": "No model loaded", "no_model": True}
        result = self.weight_analyzer.tensor_stats(self.current_model, tensor_name)
        # An edited tensor's statistics already include the edit (it is applied
        # in place), but the inspector also needs the edit log to badge it.
        if self.node_editor is not None and isinstance(result, dict) and "error" not in result:
            result["edits"] = self.node_editor.edits_for(tensor_name)
            result["deleted"] = self.node_editor.is_deleted(tensor_name)
        return result

    def _weight_list(self) -> dict:
        """List all tensors with names, shapes, dtypes, sizes."""
        if self.weight_analyzer is None:
            return self._missing_dep_error("list weights")
        if self.current_model is None:
            if self._is_metadata_only_model():
                return {"tensors": self.current_metadata.get("tensors", [])}
            return {"error": "No model loaded"}
        return {"tensors": self.weight_analyzer.list_tensors(self.current_model)}

    def _weight_heatmap(self, tensor_name: str, size: int = 128) -> dict:
        """
        Heatmap data for a tensor.

        GGUF weights are dequantized for the sampled rows only, so a heatmap of
        a 136M-element embedding works without loading the tensor.
        """
        if self._is_metadata_only_model() and self.weight_editor is not None:
            return self.weight_editor.heatmap(tensor_name, size)
        if self.weight_analyzer is None:
            return self._missing_dep_error("render heatmaps")
        if self.current_model is None:
            return {"error": "No model loaded", "no_model": True}
        return self.weight_analyzer.generate_heatmap(self.current_model, tensor_name, size)

    def _weight_gradient(self, tensor_name: str) -> dict:
        """Get gradient data for a tensor (if available after backward pass)."""
        if self.current_model is None:
            return {"error": "No model loaded"}
        return self.weight_analyzer.get_gradient(self.current_model, tensor_name)

    # ── Weight surgery (works on quantized GGUF models too) ──

    def _tensor_info(self) -> dict:
        """What the current model supports for inspection and editing."""
        gguf = self._is_metadata_only_model() and self.weight_editor is not None
        supported = []
        unsupported = {}
        if gguf:
            for name in getattr(self.model_loader, "gguf_tensor_info", {}) or {}:
                info = self.model_loader.get_gguf_tensor_info(name)
                from_gguf_dequant = _try_import("gguf_dequant")
                type_id = info.get("type_id")
                if from_gguf_dequant and from_gguf_dequant.is_supported(type_id):
                    supported.append(name)
                else:
                    label = from_gguf_dequant.type_name(type_id) if from_gguf_dequant else str(type_id)
                    unsupported[label] = unsupported.get(label, 0) + 1

        ops = _node_editor_mod.OPERATIONS if _node_editor_mod else (
            _weight_editor_mod.OPERATIONS if _weight_editor_mod else ()
        )
        help_text = _node_editor_mod.DESCRIPTIONS if _node_editor_mod else (
            _weight_editor_mod.DESCRIPTIONS if _weight_editor_mod else {}
        )
        definition_only = (self.current_metadata or {}).get("format") == "python"
        return {
            "model_loaded": self.current_metadata is not None,
            "quantized": bool(gguf),
            "python_definition": bool(definition_only),
            "editable": bool(self.node_editor and self.node_editor._available()),
            "operations": list(ops),
            "operation_help": dict(help_text),
            "readable_tensors": len(supported) if gguf else None,
            "unreadable_quant_types": unsupported if gguf else None,
            "pending": self.node_editor.pending() if self.node_editor else {
                "edited": {}, "deleted": [], "edit_count": 0, "delete_count": 0,
            },
        }

    def _tensor_edit(self, tensor_name: str, op: str, params: dict = None) -> dict:
        """Apply a modification to a tensor's weights (with exact undo)."""
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        result = self.node_editor.apply([tensor_name], op, params)
        if "error" in result:
            return result
        return {
            "ok": True,
            "tensor": tensor_name,
            "op": op,
            "edits": (result.get("edits") or {}).get(tensor_name, []),
            "params_modified": result.get("params_modified", 0),
            "message": result.get("message", f"{tensor_name}: {op} applied"),
        }

    def _tensor_delete(self, tensor_name: str, deleted: bool = True) -> dict:
        """Remove a node from the model/export, or restore it, exactly.

        This is the Weight Explorer's Delete button: "delete" there means the
        tensor is absent from the exported checkpoint (mode="remove"), which
        matches what the inspector tells the user. The Unlearn panel offers
        ablation separately, where the tensor stays and is exported as zeros.
        """
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        if deleted:
            result = self.node_editor.delete([tensor_name], mode="remove")
            if "error" in result:
                return result
            return {
                "ok": True,
                "tensor": tensor_name,
                "deleted": True,
                "params_affected": result.get("params_affected", 0),
                "message": result.get("message", f"{tensor_name} deleted"),
            }
        result = self.node_editor.restore([tensor_name])
        if "error" in result:
            return result
        return {
            "ok": True,
            "tensor": tensor_name,
            "deleted": False,
            "message": f"{tensor_name} restored to its original weights.",
        }

    def _tensor_reset(self) -> dict:
        """Discard every pending weight edit and node deletion."""
        restored = 0
        if self.node_editor is not None and self.node_editor._available():
            result = self.node_editor.restore()
            restored = int(result.get("restored") or 0)
        if self.unlearn_engine is not None:
            try:
                restored += int(self.unlearn_engine.restore() or 0)
            except Exception:
                pass
        return {
            "ok": True,
            "restored": restored,
            "message": (f"Restored {restored} tensor(s); all pending edits discarded."
                        if restored else "Nothing to reset."),
        }

    def _tensor_pending(self) -> dict:
        """Everything queued for the next export."""
        if self.node_editor is not None:
            return self.node_editor.pending()
        return {"edited": {}, "deleted": [], "edit_count": 0, "delete_count": 0}

    # ── Node targets (batch, used by the Unlearn panel) ──

    def _node_apply(self, names, op: str = "zero", params: dict = None) -> dict:
        """Apply one operation to a list of selected nodes."""
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        return self.node_editor.apply(list(names or []), op, params or {})

    def _node_delete(self, names, mode: str = "ablate") -> dict:
        """Delete the selected nodes from the loaded model."""
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        return self.node_editor.delete(list(names or []), mode=mode)

    def _node_restore(self, names=None) -> dict:
        """Restore selected nodes, or every edited/deleted node."""
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        return self.node_editor.restore(list(names) if names else None)

    def _node_pending(self) -> dict:
        if self.node_editor is None:
            return {"edited": {}, "deleted": [], "edit_count": 0, "delete_count": 0}
        return self.node_editor.pending()

    def _tensor_export_one(self, name: str = None, path: str = None) -> dict:
        """Write ONE tensor (with pending edits applied) to its own file.

        Right-click ▸ Export Tensor used to call tensor_export, which writes the
        entire model — surprising, slow, and useless when the point is to pull a
        single weight out for inspection. This writes just the requested tensor
        as .npy (raw), .safetensors (named) or .json (small tensors only).
        """
        import numpy as np

        if not name or not isinstance(name, str):
            return {"error": "No tensor name provided."}
        if path is None or not isinstance(path, str):
            return {"error": "No export path provided."}

        ext = os.path.splitext(path)[1].lower()

        # Preferred path: the quantised editor. It streams, so even a 136M-element
        # embedding exports without ever being fully materialised, and pending
        # edits are applied as the chunks go by.
        if self.weight_editor is not None and self.weight_editor.supports(name):
            if ext not in (".npy", ".safetensors"):
                return {
                    "error": (
                        f"Per-tensor export writes .npy or .safetensors, not "
                        f"\"{ext or '(no extension)'}\". Choose one of those."
                    )
                }
            try:
                return self.weight_editor.export_tensor_stream(name, path, dtype="float32")
            except ValueError as e:
                return {"error": str(e)}
            except OSError as e:
                return {"error": f"Could not write {path}: {e}"}

        values = None
        source = None

        # Fall back to a real state_dict when the model is loaded in memory.
        if values is None and self.model_loader is not None:
            data = None
            try:
                data = self.model_loader.get_tensor_data(name)
            except Exception as e:
                return {"error": f"Could not read {name}: {e}"}
            if data is None:
                return {"error": f"Unknown tensor: {name}"}
            try:
                import torch as _torch
                if isinstance(data, _torch.Tensor):
                    data = data.detach().to("cpu").float().numpy()
            except Exception:
                pass
            values = np.asarray(data)
            source = "model"

        if values is None:
            return {"error": "No model loaded"}

        try:
            if ext == ".safetensors":
                from safetensors.numpy import save_file
                # safetensors needs contiguous arrays.
                save_file({name: np.ascontiguousarray(values.astype(np.float32))}, path)
            elif ext == ".json":
                if values.size > 100000:
                    return {"error": f"{name} has {values.size} values — too many for JSON. Use .npy or .safetensors."}
                import json as _json
                with open(path, "w", encoding="utf-8") as fh:
                    _json.dump({"name": name, "shape": list(values.shape), "values": values.tolist()}, fh)
            else:
                np.save(path, np.ascontiguousarray(values))
        except Exception as e:
            return {"error": f"Could not write {path}: {e}"}

        try:
            size = os.path.getsize(path)
        except OSError:
            size = int(values.nbytes)
        return {
            "name": name,
            "path": path,
            "shape": list(values.shape),
            "dtype": str(values.dtype),
            "count": int(values.size),
            "size_bytes": size,
            "source": source,
            "format": ext.lstrip(".") or "npy",
        }

    # Formats the exporter can actually write. Anything else is rejected up
    # front rather than half-written (the dialog used to offer GGUF and ONNX,
    # which this backend has no writer for, and "pt" — a name model_loader does
    # not accept, so PyTorch export failed with "Unsupported save format: pt").
    EXPORT_FORMAT_ALIASES = {
        "safetensors": "safetensors",
        "pt": "pytorch",
        "pytorch": "pytorch",
        "bin": "pytorch",
        "ckpt": "pytorch",
    }

    @staticmethod
    def _verify_export(path: str) -> dict:
        """Re-read a written checkpoint and prove it is complete.

        The GGUF exporter streams tensors and writes a hand-built header, so a
        truncated write is the failure mode worth catching — and the only way to
        catch it is to read the file back. Only safetensors has a header we can
        check this way; a torch checkpoint is opaque without unpickling, so it
        is reported as unverified instead of failed.
        """
        import json as _json

        try:
            size = os.path.getsize(path)
        except OSError as e:
            return {"ok": False, "error": f"{path} is not readable: {e}"}

        if not path.lower().endswith(".safetensors"):
            return {"ok": True, "skipped": True, "size_bytes": size, "note": "header verification is safetensors-only"}

        try:
            with open(path, "rb") as fh:
                raw = fh.read(8)
                if len(raw) < 8:
                    return {"ok": False, "error": "file is shorter than a safetensors header"}
                header_len = int.from_bytes(raw, "little")
                if header_len <= 0 or header_len > 100 * 1024 * 1024:
                    return {"ok": False, "error": f"implausible header length ({header_len}) — not a safetensors file"}
                header = _json.loads(fh.read(header_len))
            data_start = 8 + header_len
            tensors = {k: v for k, v in header.items() if k != "__metadata__"}
            if not tensors:
                return {"ok": False, "error": "no tensors in the written file"}
            # Every tensor's declared offsets must fit inside the file.
            worst = max(t.get("data_offsets", [0, 0])[1] for t in tensors.values())
            if data_start + worst > size:
                return {
                    "ok": False,
                    "error": f"truncated: header promises {data_start + worst} bytes but the file is {size}",
                }
            return {"ok": True, "tensor_count": len(tensors), "size_bytes": size}
        except Exception as e:
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}

    def _tensor_export(self, path: str = None, dtype: str = "float16", verify: bool = False) -> dict:
        """
        Write the model (with pending edits applied) to a new checkpoint.

        For a quantized GGUF this is the bridge to full gradient-based
        unlearning: the exported Safetensors model can be reloaded and trained.
        With `verify` the file is read back so a truncated write is reported
        instead of silently producing an unloadable checkpoint.
        """
        if path is None or not isinstance(path, str):
            return {"error": "No export path provided."}
        if self.node_editor is None or not self.node_editor._available():
            return {"error": "No model loaded"}
        try:
            result = self.node_editor.export(path, dtype=dtype, verify=verify)
        except ValueError as e:
            return {"error": str(e)}
        except OSError as e:
            return {"error": f"Could not write {path}: {e}"}

        omitted = int(result.get("deleted_omitted") or 0)
        ablated = int(result.get("ablated_written") or 0)
        result["message"] = (
            f"Exported {result.get('tensor_count', 0)} tensors to Safetensors"
            + (f", omitting {omitted} removed node(s)" if omitted else "")
            + (f", writing {ablated} ablated node(s) as zeros" if ablated else "")
            + ". Reload this file to inspect the edited weights."
        )
        check = result.get("verification")
        if verify and check is not None:
            if not check.get("ok"):
                result["error"] = f"Export written but failed verification: {check.get('error')}"
                return result
            result["message"] += f" Verified: {check.get('tensor_count')} tensors readable."
        return result

    # ── Unlearning via targeted node surgery ──

    # The UI's method names predate this implementation. Gradient methods are
    # accepted but mapped onto the closest real tensor operation, because a
    # weights-only checkpoint has no autograd graph to train. The result always
    # records the mapping; it never claims a gradient step happened.
    UNLEARN_OP_ALIASES = {
        "node_ablation": ("zero", {}),
        "magnitude_prune": ("prune", {}),
        "noise_injection": ("add_noise", {}),
        "attenuate": ("scale", {}),
        "gradient_forgetting": ("zero", {}),
        "gradient_forget": ("zero", {}),
        "gradient_baseline": ("zero", {}),
        "retain_aware": ("scale", {}),
        "knowledge_distill": ("scale", {}),
    }

    def _unlearn_nodes(self, config: dict) -> dict:
        """
        Apply real tensor surgery to the selected nodes.

        This is the only unlearning path that can be honest for a weights-only
        checkpoint: no forward pass, tokenizer or dataset exists, so gradient
        descent is impossible. Each selected tensor is edited in place (zeroed,
        pruned, attenuated or noised), the exact parameter count that changed is
        reported, and the original values are retained for an exact restore.

        Target selection is never guessed. Explicit ``nodes`` are used, or a
        name match on ``target`` when one exists. Otherwise the job refuses and
        tells the caller to select nodes.
        """
        if self.node_editor is None or not self.node_editor._available():
            return self._missing_dep_error("run unlearning")

        config = dict(config or {})
        requested = str(config.get("method") or "retain_aware")
        op, params = self.UNLEARN_OP_ALIASES.get(requested, ("zero", {}))
        params = dict(params)
        if op == "prune":
            params["fraction"] = float(config.get("fraction", 0.35))
        elif op == "scale":
            params["factor"] = float(config.get("factor", 0.25))
        elif op == "add_noise":
            params["std"] = float(config.get("noise_std", 0.02))

        names = [n for n in (config.get("nodes") or []) if self.node_editor.supports(n)]
        targeting = "explicit node selection" if names else "no selection"
        target = str(config.get("target") or "").strip()

        if not names and target:
            needle = target.lower()
            names = [
                n for n in self.node_editor.names()
                if needle in n.lower() and self.node_editor.supports(n)
            ]
            if names:
                targeting = f"heuristic name match on '{target}'"

        if not names:
            available = [n for n in self.node_editor.names() if self.node_editor.supports(n)]
            sample = ", ".join(available[:8]) if available else "none"
            return {
                "error": (
                    f"No node was selected for target '{target or '(none)'}'. "
                    "Tensors are not chosen arbitrarily, because editing unrelated "
                    "weights would not do what the target implies. Select nodes in "
                    "the graph or weight list first. Available tensors include: "
                    f"{sample}"
                ),
                "needs_nodes": True,
                "available_count": len(available),
                "available_sample": available[:12],
            }

        result = self.node_editor.apply(names, op, params)
        if "error" in result:
            return result

        applied = result.get("tensors") or []
        changed = int(result.get("params_modified") or 0)
        job_id = f"surgery-{int(time.time())}"
        summary = {
            "job_id": job_id,
            "method": op,
            "requested_method": requested,
            "method_remapped_from": requested if requested != op else None,
            "technique": (
                "weight surgery on a quantized model" if self.node_editor.is_gguf()
                else "in-place tensor surgery on the loaded state dict"
            ),
            "targeting": targeting,
            "tensors_modified": applied,
            "tensor_count": len(applied),
            "detail": result.get("details") or [],
            "failures": result.get("failures") or [],
            "params_modified": changed,
            "params_modified_is_size": bool(result.get("params_modified_is_size")),
            "nodes_erased": len(applied),
            "total_nodes": len(applied),
            "status": "completed",
            "progress": 100,
            "phase": "completed",
            "elapsed": 0,
            "message": (
                f"{op} applied to {len(applied)} node(s); {changed:,} parameters "
                f"changed. This is exact tensor surgery, not gradient training — "
                f"no capability score is claimed. Undo restores the originals; "
                f"Export writes the edited weights."
            ),
        }
        self.last_surgery_job = summary
        return summary

    def _unlearn_start(self, config: dict) -> dict:
        """Run unlearning as real node surgery on the loaded weights."""
        if (self.current_metadata or {}).get("format") == "python":
            return {
                "error": (
                    "This is a Python model definition, not a checkpoint. There are "
                    "no numeric weights to edit or unlearn. Load the saved "
                    ".safetensors/.pt weights for this definition instead."
                ),
                "definition_only": True,
            }
        if self.node_editor is not None and self.node_editor._available():
            return self._unlearn_nodes(config)
        if self.unlearn_engine is not None and self.current_model is not None:
            job_id = self.unlearn_engine.start(
                model=self.current_model,
                config=config,
                device=self.device_manager.device if self.device_manager else "cpu",
                callback=self._unlearn_progress_callback,
            )
            return {"job_id": job_id, "status": "started"}
        if self.current_model is None and not self._is_metadata_only_model():
            return {"error": "No model loaded"}
        return self._missing_dep_error("run unlearning")

    def _unlearn_progress(self, job_id: str = None) -> dict:
        """Current progress of a surgery job (which completes synchronously)."""
        if not job_id:
            return {"error": "No job_id provided."}
        job = getattr(self, "last_surgery_job", None)
        if job and job.get("job_id") == job_id:
            return job
        if self.unlearn_engine is None:
            return self._missing_dep_error("read unlearning progress")
        return self.unlearn_engine.get_progress(job_id)

    def _unlearn_cancel(self, job_id: str = None) -> dict:
        """Cancel a running job. Surgery jobs are already finished."""
        if not job_id:
            return {"error": "No job_id provided."}
        job = getattr(self, "last_surgery_job", None)
        if job and job.get("job_id") == job_id:
            return {"status": "completed", "cancelled": False,
                    "message": "Tensor surgery is synchronous, so this job already finished."}
        if self.unlearn_engine is None:
            return self._missing_dep_error("cancel unlearning")
        self.unlearn_engine.cancel(job_id)
        return {"status": "cancelled"}

    def _unlearn_stop(self) -> dict:
        """Undo every tensor this session changed, exactly."""
        restored = 0
        if self.node_editor is not None and self.node_editor._available():
            result = self.node_editor.restore()
            restored += int(result.get("restored") or 0)
        if self.unlearn_engine is not None:
            try:
                restored += int(self.unlearn_engine.restore() or 0)
            except Exception:
                pass
        return {"status": "stopped", "restored_tensors": restored}

    def _unlearn_progress_callback(self, job_id: str, data: dict):
        """Called from the unlearn thread to update progress."""
        # Store progress data — the Electron side polls _unlearn_progress
        pass

    # ── Retraining (real LoRA fit via the repository's fabric trainer) ──

    def _repo_on_path(self) -> str:
        """Make the repository's `ml` package importable from this backend."""
        root = self._repo_root()
        if root not in sys.path:
            sys.path.insert(0, root)
        return root

    def _retrain_source(self) -> dict:
        """The trainable model behind the current load, if there is one."""
        meta = self.current_metadata or {}
        source = meta.get("source_dir")
        if not source:
            candidate = meta.get("path")
            if candidate and os.path.isdir(candidate):
                source = candidate
        if not source or not os.path.isdir(source):
            return {"base_model": None, "reason": (
                "Retraining needs a HuggingFace model directory (config.json, "
                "tokenizer files and weight files). A single .safetensors/.gguf "
                "file has no architecture or tokenizer, so no forward pass can run."
            )}
        config_path = os.path.join(source, "config.json")
        if not os.path.exists(config_path):
            return {"base_model": None, "reason": f"{source} has no config.json."}
        tokenizer_markers = (
            "tokenizer.json", "tokenizer_config.json", "tokenizer.model",
            "vocab.json", "merges.txt", "spiece.model", "sentencepiece.bpe.model",
        )
        if not any(os.path.exists(os.path.join(source, name)) for name in tokenizer_markers):
            return {"base_model": None, "reason": (
                f"{source} has no tokenizer files. LoRA training needs a tokenizer "
                "to turn the probe text into tokens."
            )}
        return {"base_model": os.path.abspath(source), "reason": None}

    def _retrain_preflight(self, capability: str = "python") -> dict:
        """Report exactly what is needed to train, without pretending to train.

        Training is a genuine gradient run through ml.modules.trainer, which
        requires transformers + peft and a tokenizer. When any of that is
        missing this returns the blockers instead of failing mid-run.
        """
        self._repo_on_path()
        import importlib.util

        source = self._retrain_source()
        blockers = []
        if source["base_model"] is None:
            blockers.append(source["reason"])

        deps = {}
        for name in ("torch", "transformers", "peft"):
            deps[name] = importlib.util.find_spec(name) is not None
            if not deps[name]:
                blockers.append(
                    f"Python package '{name}' is not installed for this backend."
                )

        examples = []
        retain = []
        probe_hash = ""
        capability_norm = str(capability or "python").strip().lower()
        try:
            from ml.capabilities import register_capabilities
            specs = register_capabilities()
            if capability_norm not in specs:
                blockers.append(
                    f"Unknown capability '{capability}'. Available: "
                    + ", ".join(sorted(specs))
                )
            else:
                spec = specs[capability_norm]
                examples = list(spec.examples)
                retain = list(spec.retain_examples)
                probe_hash = spec.probe_suite_hash
        except Exception as exc:
            blockers.append(f"Could not load capability probes: {type(exc).__name__}: {exc}")

        if not examples:
            blockers.append("No training examples were found for that capability.")

        return {
            "ready": not blockers,
            "blockers": blockers,
            "dependencies": deps,
            "base_model": source["base_model"],
            "capability": capability_norm,
            "example_count": len(examples),
            "retain_count": len(retain),
            "probe_suite_hash": probe_hash,
            "install_command": (
                "python3 -m pip install transformers peft accelerate"
                if not (deps.get("transformers") and deps.get("peft")) else None
            ),
            "note": (
                "This trains a LoRA delta against the loaded HuggingFace directory. "
                "It is a real gradient run, but the resulting module is reported "
                "unverified unless it is scored against probes."
            ),
        }

    def _retrain_start(self, config: dict) -> dict:
        """Start a real LoRA training run in the background."""
        self._repo_on_path()
        config = dict(config or {})
        capability = str(config.get("capability") or config.get("target") or "python")
        pre = self._retrain_preflight(capability)
        if not pre.get("ready"):
            return {
                "error": "Retraining cannot start — preflight found blockers.",
                "blockers": pre.get("blockers") or [],
                "preflight": pre,
                "missing_dependencies": True,
            }

        job_id = f"retrain-{int(time.time())}-{len(self.retrain_jobs) + 1}"
        job = {
            "job_id": job_id,
            "id": job_id,
            "status": "running",
            "phase": "loading base model",
            "progress": 0,
            "current_step": 0,
            "total_steps": int(config.get("num_steps", 60) or 60),
            "metrics": {"total_loss": [], "forget_loss": [], "retain_loss": []},
            "capability": capability,
            "base_model": pre.get("base_model"),
            "start_time": time.time(),
            "elapsed": 0,
            "message": None,
            "error": None,
        }
        self.retrain_jobs[job_id] = job

        thread = threading.Thread(
            target=self._run_retrain, args=(job, config, pre), daemon=True
        )
        thread.start()
        return {"job_id": job_id, "status": "started", "preflight": pre}

    def _run_retrain(self, job: dict, config: dict, pre: dict) -> None:
        """Worker: fit the LoRA with the repository's trainer, report progress."""
        try:
            from ml.capabilities import get_capability
            from ml.modules.trainer import TrainConfig, train_module

            spec = get_capability(job["capability"])
            train_config = TrainConfig(
                capability=job["capability"],
                num_steps=int(config.get("num_steps", 60) or 60),
                learning_rate=float(config.get("learning_rate", 2e-4) or 2e-4),
                batch_size=int(config.get("batch_size", 2) or 2),
                lora_r=int(config.get("lora_r", 8) or 8),
                retain_weight=float(config.get("retain_weight", 1.0) or 1.0),
                device=(
                    self.device_manager.device
                    if self.device_manager is not None
                    and self.device_manager.device in ("cuda", "mps", "cpu")
                    else None
                ),
            )

            def on_progress(entry: dict) -> None:
                job["current_step"] = int(entry.get("step", 0))
                job["progress"] = round(float(entry.get("progress", 0)) * 100, 1)
                job["phase"] = "training LoRA"
                job["metrics"]["total_loss"].append(entry.get("total_loss"))
                job["metrics"]["forget_loss"].append(entry.get("forget_loss"))
                if entry.get("retain_loss") is not None:
                    job["metrics"]["retain_loss"].append(entry.get("retain_loss"))
                job["elapsed"] = round(time.time() - job["start_time"], 1)

            manifest = train_module(
                base_model=pre["base_model"],
                examples=list(spec.examples),
                retain_examples=list(spec.retain_examples),
                config=train_config,
                output_root=self._fabric_root(),
                probe_suite=spec.probe_suite.name,
                probe_suite_hash=spec.probe_suite_hash,
                progress=on_progress,
                notes=(
                    "Trained from the desktop app's Retrain action. Not scored: "
                    "the manifest stays unverified until probes are run."
                ),
            )
            job["status"] = "completed"
            job["phase"] = "completed"
            job["progress"] = 100
            job["module"] = manifest.to_dict() if hasattr(manifest, "to_dict") else {}
            job["module_dir"] = str(os.path.join(self._fabric_root(), getattr(manifest, "id", "")))
            job["message"] = (
                f"Trained LoRA '{manifest.id}' for capability '{job['capability']}' "
                f"({job['total_steps']} steps). Saved to {job['module_dir']}. "
                "Verification is False until the module is scored against its probes."
            )
        except Exception as exc:
            job["status"] = "failed"
            job["phase"] = "error"
            job["error"] = f"{type(exc).__name__}: {exc}"
            job["traceback"] = traceback.format_exc()[-2000:]
        finally:
            job["elapsed"] = round(time.time() - job["start_time"], 1)

    def _retrain_progress(self, job_id: str = None) -> dict:
        if not job_id:
            return {"error": "No job_id provided."}
        job = self.retrain_jobs.get(job_id)
        if job is None:
            return {"error": "Retrain job not found"}
        job["elapsed"] = round(time.time() - job["start_time"], 1)
        return job

    # ── Evaluation ──

    def _eval_probes(self, config: dict) -> dict:
        """Run evaluation probes against the current model."""
        if self.eval_engine is None:
            return self._missing_dep_error("run evaluation probes")
        if self.current_model is None and not self._is_metadata_only_model():
            return {"error": "No model loaded"}
        # A metadata-only model reaches the evaluator with no state dict on
        # purpose: it returns the honest "evaluation needs a tokenizer" refusal.
        return self.eval_engine.run_probes(self.current_model, config)

    # ── Export ──

    def _model_export(self, path: str, format: str = "safetensors", verify: bool = False) -> dict:
        """Export the current (possibly modified) model to disk.

        `format` accepts the dialog's friendly names ("pt", "bin", "ckpt") as
        well as the internal ones, so choosing "PyTorch Checkpoint" works
        instead of failing with "Unsupported save format: pt".
        """
        if self.model_loader is None:
            return self._missing_dep_error("export models")
        # A quantized model has no live state dict to hand to the generic
        # saver; its only real export path is the streaming tensor writer.
        if self._is_metadata_only_model():
            if str(format).lower() != "safetensors":
                return {
                    "error": (
                        "A quantized model can only be exported as Safetensors. "
                        "Choose the Safetensors format, then convert it with the "
                        "target format's own tooling."
                    ),
                    "unsupported_format": True,
                }
            return self._tensor_export(path, "float16", verify)
        # Check the format before the model: an unsupported format is knowable
        # without a loaded model, and reporting "No model loaded" for a format
        # that could never work sends the user down the wrong path.
        internal = self.EXPORT_FORMAT_ALIASES.get(str(format).lower())
        if internal is None:
            return {
                "error": (
                    f"This build can write Safetensors and PyTorch checkpoints, not \"{format}\". "
                    "Export Safetensors and convert it with the target format's own tooling."
                ),
                "unsupported_format": True,
            }
        result = self.model_loader.save(self.current_model, self.current_metadata, path, internal)
        if isinstance(result, dict) and verify and not result.get("error"):
            check = self._verify_export(path)
            result["verification"] = check
            if not check.get("ok"):
                result["error"] = f"Export written but failed verification: {check.get('error')}"
        return result

    # ── Capability Fabric ──

    # The registry is plain JSON plus adapter files, so this is readable on a
    # machine with no torch — the same promise `cli.py module list` makes.
    def _repo_root(self) -> str:
        """The unlearn-studio checkout this backend ships inside.

        server.py lives at <repo>/apps/desktop/backend/server.py, so four
        parents up is the repository root. Resolved from the file rather than
        the process cwd, which Electron does not guarantee.
        """
        here = os.path.abspath(__file__)
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(here))))

    def _fabric_root(self) -> str:
        """Where capability modules live.

        Matches the CLI default (`storage/modules` relative to the repo root)
        and honours REMAP_MODULE_ROOT so a user who trains modules elsewhere
        sees them here without moving files.
        """
        override = os.environ.get("REMAP_MODULE_ROOT")
        if override:
            return os.path.abspath(os.path.expanduser(override))
        return os.path.join(self._repo_root(), "storage", "modules")

    def _fabric_list(self) -> dict:
        """List registered capability modules with an integrity report.

        Read-only on purpose: registering, replacing or deleting a module is a
        deliberate CLI action, not something a UI click should do by accident.
        """
        root = self._fabric_root()
        if not os.path.isdir(root):
            return {
                "root": root,
                "exists": False,
                "count": 0,
                "ok": True,
                "damaged": [],
                "modules": [],
            }

        repo = self._repo_root()
        if repo not in sys.path:
            sys.path.insert(0, repo)
        try:
            from ml.registry import CapabilityRegistry, RegistryCorrupt
        except Exception as e:  # pragma: no cover - only on a broken checkout
            return {
                "root": root,
                "error": f"The capability registry could not be imported: {e}",
                "unavailable": True,
                "modules": [],
            }

        try:
            registry = CapabilityRegistry(root)
            report = registry.validate()
            modules = [m.to_dict() for m in registry.all()]
        except RegistryCorrupt as e:
            # A corrupt index is a damaged registry, not a missing feature.
            return {
                "root": root,
                "exists": True,
                "corrupt": True,
                "ok": False,
                "count": 0,
                "damaged": [{"id": "registry.json", "reason": str(e)}],
                "modules": [],
            }
        except Exception as e:
            return {"root": root, "error": f"Could not read {root}: {e}", "modules": []}

        return {
            "root": root,
            "exists": True,
            "count": len(modules),
            "ok": bool(report.get("ok")),
            "damaged": report.get("damaged", []),
            "modules": modules,
        }

    # ── Info ──

    # Deleting model files is deliberately narrow: only inside the folder the
    # app itself downloads into. A generic delete RPC would be a loaded gun.
    APP_DOWNLOAD_SUBDIR = os.path.join("Downloads", "remap-studio-models")

    def _file_delete(self, path: str = None) -> dict:
        """Delete one model file from the app's own downloads folder."""
        if not path or not isinstance(path, str):
            return {"error": "No path provided."}

        home = os.path.expanduser("~")
        allowed_root = os.path.realpath(os.path.join(home, self.APP_DOWNLOAD_SUBDIR))
        target = os.path.realpath(os.path.abspath(os.path.expanduser(path)))

        # `commonpath` (not startswith) so /models-evil cannot masquerade as
        # /models, and the realpath call resolves symlinks first.
        try:
            inside = os.path.commonpath([allowed_root, target]) == allowed_root
        except ValueError:
            inside = False
        if not inside or target == allowed_root:
            return {
                "error": (
                    "Only files inside " + allowed_root + " can be deleted from the app. "
                    "Remove other files in Finder."
                ),
                "outside_downloads": True,
            }
        if not os.path.isfile(target):
            return {"error": f"Not a file: {target}"}

        try:
            freed = os.path.getsize(target)
        except OSError:
            freed = 0
        try:
            os.remove(target)
        except OSError as e:
            return {"error": f"Could not delete {target}: {e}"}
        return {"ok": True, "path": target, "freed_bytes": freed}

    def _system_info(self) -> dict:
        """Get system info: Python version, torch version, available memory, etc."""
        torch = _try_import("torch")
        psutil = _try_import("psutil")
        if torch is None:
            info = {
                "python": sys.version,
                "torch": None,
                "cuda_available": False,
                "cuda_version": None,
                "mps_available": False,
                "ram_total_gb": None,
                "ram_available_gb": None,
                "cpu_count": os.cpu_count(),
                "device": "unavailable",
                "degraded": True,
                "import_errors": list(_IMPORT_ERRORS),
            }
            if psutil is not None:
                try:
                    vm = psutil.virtual_memory()
                    info["ram_total_gb"] = round(vm.total / (1024**3), 1)
                    info["ram_available_gb"] = round(vm.available / (1024**3), 1)
                except Exception:
                    pass
            return info

        info = {
            "python": sys.version,
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "cuda_version": torch.version.cuda if torch.cuda.is_available() else None,
            "mps_available": hasattr(torch.backends, "mps") and torch.backends.mps.is_available(),
            "cpu_count": os.cpu_count(),
            "device": "cpu",
        }
        if psutil is not None:
            try:
                vm = psutil.virtual_memory()
                info["ram_total_gb"] = round(vm.total / (1024**3), 1)
                info["ram_available_gb"] = round(vm.available / (1024**3), 1)
            except Exception:
                pass
        if self.device_manager is not None:
            info["device"] = str(self.device_manager.device)
        if _IMPORT_ERRORS:
            info["degraded"] = True
            info["import_errors"] = list(_IMPORT_ERRORS)
        return info


def main():
    backend = Backend()

    # Send ready signal
    write_response({"jsonrpc": "2.0", "method": "ready", "params": backend._system_info()})

    # Main message loop — read JSON-RPC from stdin, write responses to stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            write_response({"jsonrpc": "2.0", "error": "Invalid JSON"})
            continue

        method = request.get("method", "")
        params = request.get("params", {})
        req_id = request.get("id")

        result = backend.handle(method, params)

        if req_id is not None:
            response = {"jsonrpc": "2.0", "id": req_id}
            if "error" in result:
                response["error"] = result["error"]
            else:
                response["result"] = result.get("result", result)
            write_response(response)


def write_response(response: dict):
    """Write a JSON-RPC response to stdout."""
    try:
        line = json.dumps(response) + "\n"
        sys.stdout.write(line)
        sys.stdout.flush()
    except (BrokenPipeError, OSError):
        pass


if __name__ == "__main__":
    main()
