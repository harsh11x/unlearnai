"""
Node editor — real, reversible surgery on individual tensors ("nodes").

Two kinds of model reach this module:

* a live state dict (Safetensors / PyTorch / pickle / NumPy). Tensors are edited
  in place, and the original of every touched tensor is cloned first so
  ``restore()`` is exact.
* a quantized GGUF, where the edit log in ``weight_editor`` is the source of
  truth and is simply delegated to.

What "deleting a node" means here
---------------------------------
Two operations, both real and both reversible:

    mode="ablate"  zero the tensor in place. The layer stops contributing; every
                   statistic and every later export shows the zeroed weights.
    mode="remove"  omit the tensor from the model entirely (and from the export).
                   The original is kept in memory so it can be restored.

This is tensor ablation, not verified capability removal. Zeroing a weight
matrix does not prove the model can no longer write Python, and nothing in this
module claims it can — the caller reports the exact tensors and parameter
counts that changed, and nothing more.
"""

import json
import os
from typing import Any, Optional


# Operations shared with the quantized editor. `restore` is handled separately.
OPERATIONS = (
    "zero",
    "scale",
    "clamp",
    "add_noise",
    "prune",
    "randomize",
    "shift",
    "restore",
)

DESCRIPTIONS = {
    "zero": "Zero every weight in this tensor. The layer stops contributing — tensor ablation.",
    "scale": "Multiply all weights by a factor. Use < 1 to attenuate a layer, > 1 to amplify it.",
    "clamp": "Clip weights into a range, removing outliers.",
    "add_noise": "Add gaussian noise. A small amount degrades a tensor gradually.",
    "prune": "Zero the smallest fraction of weights (sparsification).",
    "randomize": "Re-initialise the tensor from a normal distribution.",
    "shift": "Add a constant to every weight (bias shift).",
    "restore": "Discard every edit for this tensor and put its exact original weights back.",
}


def _label(op: str, params: dict) -> str:
    if op == "zero":
        return "zeroed (ablated)"
    if op == "scale":
        return f"×{params.get('factor', 1.0):g}"
    if op == "shift":
        return f"{float(params.get('value', 0.0)):+g}"
    if op == "clamp":
        return f"clamp[{params.get('min', '−∞')}, {params.get('max', '∞')}]"
    if op == "add_noise":
        return f"noise σ={params.get('std', 0.01):g}"
    if op == "prune":
        return f"pruned {float(params.get('fraction', 0.1)) * 100:.0f}%"
    if op == "randomize":
        return f"randomized σ={params.get('std', 0.02):g}"
    return op


class NodeEditor:
    """Edits tensors of the currently loaded model, with exact undo."""

    def __init__(self):
        self.model: Optional[dict] = None
        self.metadata: dict = {}
        self.gguf = None
        self.originals: dict[str, Any] = {}
        self.removed: dict[str, Any] = {}
        self.edits: dict[str, list[dict]] = {}
        # `deleted` is the set omitted from the export (mode="remove").
        # `ablated` tensors stay in the model and are exported as zeros, so the
        # architecture keeps its tensor shapes — the standard meaning of
        # ablation. Keeping the two apart is what makes the two modes differ.
        self.deleted: set[str] = set()
        self.ablated: set[str] = set()

    # ── wiring ───────────────────────────────────────────────────────────

    def attach(self, model=None, metadata: dict = None, gguf_editor=None) -> None:
        """Point the editor at a freshly loaded model and clear prior edits."""
        # A live state dict always wins: metadata-only GGUF models have model=None.
        self.model = model if isinstance(model, dict) else None
        self.metadata = metadata or {}
        self.gguf = gguf_editor if self.model is None else None
        self.originals = {}
        self.removed = {}
        self.edits = {}
        self.deleted = set()
        self.ablated = set()

    def _available(self) -> bool:
        return self.model is not None or self.gguf is not None

    def is_gguf(self) -> bool:
        return self.model is None and self.gguf is not None

    def names(self) -> list[str]:
        if self.model is not None:
            return [n for n, t in self.model.items() if hasattr(t, "shape")]
        if self.gguf is not None:
            # Include tensors already marked deleted: restore() must be able to
            # find them, and the UI lists them so they can be brought back.
            loader = getattr(self.gguf, "loader", None)
            info = getattr(loader, "gguf_tensor_info", None)
            if info:
                return list(info.keys())
            return list(self.gguf.tensor_names())
        return []

    def supports(self, name: str) -> bool:
        if self.model is not None:
            tensor = self.model.get(name)
            return tensor is not None and hasattr(tensor, "shape")
        if self.gguf is not None:
            return bool(self.gguf.supports(name))
        return False

    # ── editing ──────────────────────────────────────────────────────────

    def apply(self, names, op: str, params: dict = None) -> dict:
        """Apply one operation to every requested tensor."""
        params = dict(params or {})
        if not self._available():
            return {"error": "No model is loaded."}
        if op == "restore":
            return self.restore(names)
        if op not in OPERATIONS:
            return {
                "error": f"Unknown operation '{op}'. Supported: {', '.join(OPERATIONS)}"
            }

        requested = list(names or [])
        if not requested:
            return {"error": "No tensors were selected."}
        names = [n for n in requested if self.supports(n)]
        if not names:
            if len(requested) == 1:
                return {"error": f"Tensor '{requested[0]}' not found."}
            return {"error": "None of the selected tensors exist in this model.",
                    "missing": requested}

        if self.gguf is not None:
            return self._apply_gguf(names, op, params)

        import torch

        applied, failures, details = [], [], []
        params_modified = 0

        for name in names:
            tensor = self.model.get(name)
            if tensor is None or not hasattr(tensor, "float"):
                failures.append(f"{name}: not a tensor")
                continue
            try:
                # Clone: detach().float() on a float32 tensor is a view of the
                # same storage, so an in-place edit would mutate `before` too and
                # the changed-count would always be zero.
                before = tensor.detach().float().clone()
                prior_zeros = int((before == 0).sum())
                abs_mean_before = float(before.abs().mean()) if before.numel() else 0.0

                if name not in self.originals and name not in self.removed:
                    self.originals[name] = tensor.detach().clone()

                with torch.no_grad():
                    if op == "zero":
                        tensor.zero_()
                    elif op == "scale":
                        tensor.mul_(float(params.get("factor", 1.0)))
                    elif op == "shift":
                        tensor.add_(float(params.get("value", 0.0)))
                    elif op == "clamp":
                        lo = params.get("min")
                        hi = params.get("max")
                        tensor.clamp_(min=lo, max=hi)
                    elif op == "add_noise":
                        std = float(params.get("std", 0.01))
                        seed = int(params.get("seed", 0))
                        generator = torch.Generator(device="cpu").manual_seed(seed)
                        noise = torch.randn(tensor.shape, generator=generator) * std
                        tensor.add_(noise.to(tensor.dtype))
                    elif op == "prune":
                        fraction = max(0.0, min(0.99, float(params.get("fraction", 0.1))))
                        if fraction > 0 and tensor.numel():
                            threshold = torch.quantile(
                                tensor.abs().flatten().float(), fraction
                            )
                            tensor.masked_fill_(tensor.abs() <= threshold, 0.0)
                    elif op == "randomize":
                        std = float(params.get("std", 0.02))
                        seed = int(params.get("seed", 0))
                        generator = torch.Generator(device="cpu").manual_seed(seed)
                        tensor.normal_(0.0, std, generator=generator)

                after = tensor.detach().float()
                changed = int((after != before).sum())
                params_modified += changed
                applied.append(name)
                details.append({
                    "tensor": name,
                    "shape": list(tensor.shape),
                    "params": int(before.numel()),
                    "changed": changed,
                    "zero_delta": int((after == 0).sum()) - prior_zeros,
                    "abs_mean_before": round(abs_mean_before, 6),
                    "abs_mean_after": round(
                        float(after.abs().mean()) if after.numel() else 0.0, 6
                    ),
                })
                self.edits.setdefault(name, []).append({
                    "op": op,
                    "params": params,
                    "label": _label(op, params),
                })
            except Exception as exc:
                failures.append(f"{name}: {exc}")

        if not applied:
            return {"error": "None of the selected tensors could be modified.",
                    "failures": failures}

        return {
            "ok": True,
            "op": op,
            "tensors": applied,
            "details": details,
            "failures": failures,
            "params_modified": int(params_modified),
            "tensor_count": len(applied),
            "edits": {n: [e["label"] for e in self.edits.get(n, [])] for n in applied},
            "message": f"{_label(op, params)} on {len(applied)} tensor(s), "
                       f"{params_modified:,} parameters changed.",
        }

    def _apply_gguf(self, names, op, params) -> dict:
        applied, failures, details = [], [], []
        params_modified = 0
        for name in names:
            result = self.gguf.edit(name, op, params)
            if "error" in result:
                failures.append(f"{name}: {result['error']}")
                continue
            applied.append(name)
            # The GGUF editor streams, so it does not report a per-tensor
            # changed count. The tensor size is the honest upper bound and is
            # labelled as such in the summary.
            info = self.gguf._info(name) or {}
            count = 1
            for d in info.get("shape", []) or []:
                count *= int(d)
            params_modified += count
            details.append({"tensor": name, "params": count, "changed": None})
        if not applied:
            return {"error": "None of the selected tensors could be modified.",
                    "failures": failures}
        return {
            "ok": True,
            "op": op,
            "tensors": applied,
            "details": details,
            "failures": failures,
            "params_modified": int(params_modified),
            "params_modified_is_size": True,
            "tensor_count": len(applied),
            "message": f"{_label(op, params)} on {len(applied)} tensor(s).",
        }

    def delete(self, names, mode: str = "ablate") -> dict:
        """Delete nodes: ablate them in place or omit them from the model."""
        if not self._available():
            return {"error": "No model is loaded."}
        if mode not in ("ablate", "remove"):
            return {"error": f"Unknown delete mode '{mode}'. Use 'ablate' or 'remove'."}

        requested = list(names or [])
        if not requested:
            return {"error": "No nodes were selected."}
        existing = set(self.names()) | set(self.removed)
        names = [n for n in requested if n in existing]
        if not names:
            if len(requested) == 1:
                return {"error": f"Tensor '{requested[0]}' not found."}
            return {"error": "None of the selected nodes exist in this model.",
                    "missing": requested}

        if self.gguf is not None:
            return self._delete_gguf(names, mode)

        import torch

        deleted, failures, details = [], [], []
        params_changed = 0

        for name in names:
            try:
                if mode == "remove":
                    tensor = self.model.pop(name, None)
                    if tensor is None:
                        failures.append(f"{name}: not found")
                        continue
                    if name not in self.originals and name not in self.removed:
                        self.removed[name] = tensor.detach().clone()
                    params_changed += int(tensor.numel())
                    details.append({
                        "tensor": name,
                        "shape": list(tensor.shape),
                        "params": int(tensor.numel()),
                        "changed": int(tensor.numel()),
                    })
                else:
                    tensor = self.model.get(name)
                    if tensor is None:
                        failures.append(f"{name}: not found")
                        continue
                    if name not in self.originals and name not in self.removed:
                        self.originals[name] = tensor.detach().clone()
                    with torch.no_grad():
                        tensor.zero_()
                    params_changed += int(tensor.numel())
                    details.append({
                        "tensor": name,
                        "shape": list(tensor.shape),
                        "params": int(tensor.numel()),
                        "changed": int(tensor.numel()),
                        "zero_delta": int(tensor.numel()),
                    })
                    self.edits.setdefault(name, []).append({
                        "op": "zero",
                        "params": {},
                        "label": "ablated (zeroed)",
                    })
                if mode == "remove":
                    self.deleted.add(name)
                    self.ablated.discard(name)
                else:
                    self.ablated.add(name)
                    self.deleted.discard(name)
                deleted.append(name)
            except Exception as exc:
                failures.append(f"{name}: {exc}")

        if not deleted:
            return {"error": "None of the selected nodes could be deleted.",
                    "failures": failures}

        if mode == "remove":
            verb = "removed from the model and excluded from the export"
        else:
            verb = ("ablated (zeroed; kept in the export so tensor shapes "
                    "stay intact)")
        return {
            "ok": True,
            "mode": mode,
            "deleted": deleted,
            "details": details,
            "failures": failures,
            "delete_count": len(deleted),
            "params_affected": int(params_changed),
            "message": f"{len(deleted)} node(s) {verb}. "
                       f"{params_changed:,} parameters affected. This is exact and undoable.",
        }

    def _delete_gguf(self, names, mode) -> dict:
        deleted, failures, details = [], [], []
        for name in names:
            if mode == "ablate":
                # Ablation keeps the tensor in the file, zeroed: shapes and the
                # tensor count stay intact, so the export is still loadable.
                result = self.gguf.edit(name, "zero", {})
                if "error" in result:
                    failures.append(f"{name}: {result['error']}")
                    continue
                self.gguf.delete(name, False)
                self.ablated.add(name)
                self.deleted.discard(name)
            else:
                result = self.gguf.delete(name, True)
                if "error" in result:
                    failures.append(f"{name}: {result['error']}")
                    continue
                self.deleted.add(name)
                self.ablated.discard(name)
            info = self.gguf._info(name) or {}
            count = 1
            for d in info.get("shape", []) or []:
                count *= int(d)
            deleted.append(name)
            details.append({"tensor": name, "params": count, "changed": count})
        if not deleted:
            return {"error": "None of the selected nodes could be deleted.",
                    "failures": failures}
        return {
            "ok": True,
            "mode": mode,
            "deleted": deleted,
            "details": details,
            "failures": failures,
            "delete_count": len(deleted),
            "message": f"{len(deleted)} node(s) "
                       + ("ablated (zeroed) and kept in the export."
                          if mode == "ablate"
                          else "excluded from the exported model."),
        }

    # ── undo ─────────────────────────────────────────────────────────────

    def restore(self, names=None) -> dict:
        """Put originals back. With no names, undo everything."""
        if not self._available():
            return {"error": "No model is loaded."}

        if self.gguf is not None:
            if not names:
                pending = self.gguf.pending()
                count = int(pending.get("edit_count", 0)) + int(pending.get("delete_count", 0))
                self.gguf.reset()
                return {"ok": True, "restored": count,
                        "message": "All node edits and deletions discarded."}
            # GGUF edit state lives in weight_editor, not in this object's own
            # edits/deleted sets, so validate against its pending log.
            pending = self.gguf.pending()
            known = set(pending.get("deleted") or []) | set((pending.get("edited") or {}).keys())
            restored = 0
            for name in names:
                if name not in known:
                    continue
                self.gguf.edit(name, "restore", {})
                self.gguf.delete(name, False)
                restored += 1
            return {"ok": True, "restored": restored,
                    "message": (f"Restored {restored} node(s) to their original weights."
                                if restored else "Nothing to restore for those nodes.")}

        targets = None
        if names:
            targets = [n for n in names if n in self.originals or n in self.removed
                       or n in self.deleted or n in self.edits]

        restored = 0
        candidates = set(self.originals) | set(self.removed) | set(self.ablated)
        if targets is not None:
            candidates &= set(targets)

        for name in list(candidates):
            try:
                if name in self.removed:
                    self.model[name] = self.removed.pop(name)
                else:
                    original = self.originals.get(name)
                    tensor = self.model.get(name)
                    if original is not None and tensor is not None:
                        tensor.copy_(original)
                self.originals.pop(name, None)
                self.edits.pop(name, None)
                self.deleted.discard(name)
                self.ablated.discard(name)
                restored += 1
            except Exception:
                continue

        return {
            "ok": True,
            "restored": restored,
            "message": (f"Restored {restored} node(s) to their exact original weights."
                        if restored else "Nothing to restore."),
        }

    # ── state ────────────────────────────────────────────────────────────

    def pending(self) -> dict:
        if self.gguf is not None:
            pending = self.gguf.pending()
            # The quantized editor records ablation as a zero edit, not as a
            # deletion. Derive the same fields the live-state-dict path reports
            # so the UI can show "ablated" without a second code path.
            removed = set(pending.get("deleted") or [])
            ablated = sorted(
                name
                for name, edits in self.gguf.edits.items()
                if name not in removed
                and any(getattr(edit, "op", None) == "zero" for edit in edits)
            )
            pending["ablated"] = ablated
            pending["ablate_count"] = len(ablated)
            return pending
        return {
            "edited": {k: [e["label"] for e in v] for k, v in self.edits.items() if v},
            "deleted": sorted(self.deleted),
            "ablated": sorted(self.ablated),
            "edit_count": sum(len(v) for v in self.edits.values()),
            "delete_count": len(self.deleted),
            "ablate_count": len(self.ablated),
        }

    def edits_for(self, name: str) -> list[str]:
        if self.gguf is not None:
            return [e.label for e in self.gguf.edits.get(name, [])]
        return [e["label"] for e in self.edits.get(name, [])]

    def is_deleted(self, name: str) -> bool:
        if self.gguf is not None:
            return name in self.gguf.deleted
        return name in self.deleted

    def is_ablated(self, name: str) -> bool:
        if self.gguf is not None:
            edits = self.gguf.edits.get(name) or []
            return name not in self.gguf.deleted and any(
                getattr(e, "op", None) == "zero" for e in edits
            )
        return name in self.ablated

    # ── export ───────────────────────────────────────────────────────────

    def export(self, path: str, dtype: str = "float16", verify: bool = False) -> dict:
        """Write the edited model to a new checkpoint, omitting deleted nodes."""
        if not self._available():
            raise ValueError("No model is loaded.")
        if self.gguf is not None:
            result = self.gguf.export(path, dtype=dtype)
            if verify:
                result["verification"] = self._verify_safetensors(path)
            return result

        import torch

        torch_dtype = torch.float16 if dtype == "float16" else torch.float32
        st_dtype = "F16" if dtype == "float16" else "F32"

        tensors = {
            name: tensor.detach().to(torch_dtype).contiguous().cpu()
            for name, tensor in self.model.items()
            if isinstance(tensor, torch.Tensor) and name not in self.deleted
        }
        if not tensors:
            raise ValueError("Every tensor was deleted — nothing to export.")

        from safetensors.torch import save_file

        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".part"
        save_file(tensors, tmp, metadata={"format": "pt"})
        os.replace(tmp, path)

        result = {
            "path": path,
            "format": "safetensors",
            "dtype": st_dtype,
            "tensor_count": len(tensors),
            "deleted_omitted": len(self.deleted),
            "ablated_written": len(self.ablated),
            "edits_applied": sum(len(v) for v in self.edits.values()),
            "bytes": os.path.getsize(path),
        }
        if verify:
            result["verification"] = self._verify_safetensors(path)
        return result

    @staticmethod
    def _verify_safetensors(path: str) -> dict:
        try:
            size = os.path.getsize(path)
            with open(path, "rb") as fh:
                raw = fh.read(8)
                if len(raw) < 8:
                    return {"ok": False, "error": "file is shorter than a safetensors header"}
                header_len = int.from_bytes(raw, "little")
                if header_len <= 0 or header_len > 100 * 1024 * 1024:
                    return {"ok": False, "error": f"implausible header length ({header_len})"}
                header = json.loads(fh.read(header_len))
            tensors = {k: v for k, v in header.items() if k != "__metadata__"}
            if not tensors:
                return {"ok": False, "error": "no tensors in the written file"}
            worst = max(t.get("data_offsets", [0, 0])[1] for t in tensors.values())
            if 8 + header_len + worst > size:
                return {"ok": False, "error": "truncated: header offsets exceed file size"}
            return {"ok": True, "tensor_count": len(tensors), "size_bytes": size}
        except Exception as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
