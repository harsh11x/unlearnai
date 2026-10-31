"""
Evaluation engine — refuses to fabricate a capability score.

This module used to hash each probe prompt, combine it with weight statistics,
and print the result as a capability score. That number measured nothing: it had
no forward pass, no tokenizer and no generated text. Presenting it as a
before/after capability measurement is exactly the kind of claim this project
must not make.

A real evaluation needs a model that can run a forward pass and a tokenizer that
can encode the probes. The desktop backend loads checkpoints as raw weight
dictionaries, so neither exists here. Instead of inventing a score, this engine
reports that evaluation is unsupported on this input and why.

The measured evaluation path lives in `ml/evaluation/engine.py` and is used by
the CLI with a real model adapter.
"""


class EvalEngine:
    """Honest placeholder for a capability evaluator the backend cannot run."""

    def run_probes(self, state_dict: dict, config: dict) -> dict:
        return {
            "error": (
                "Capability evaluation is not available for a weights-only "
                "checkpoint. It needs a model architecture and tokenizer to run "
                "a forward pass over the probes; this backend has only tensors. "
                "No capability score is produced, because a structural number "
                "would not measure what the model can do. Use the CLI "
                "evaluation path with a HuggingFace model directory."
            ),
            "unsupported": True,
            "reason": "weights_only_checkpoint",
            "probe_count": 0,
        }
