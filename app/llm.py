"""The one generator model: Qwen3.5-4B, which reads both text and page images."""

import os

os.environ.setdefault("USE_HUB_KERNELS", "0")  # the contest server is offline


class QwenLLM:
    def __init__(self, name: str, device: str = "cuda:0"):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(name)
        if not device.startswith("cuda"):
            dtype = torch.bfloat16  # fp32 would not fit a 20 GB laptop
        elif torch.cuda.is_bf16_supported():
            dtype = torch.bfloat16
        else:
            dtype = torch.float16  # T4
        self.model = AutoModelForImageTextToText.from_pretrained(
            name, dtype=dtype, device_map=device, attn_implementation="sdpa"
        ).eval()

    def _inputs(self, content: list[dict]):
        return self.processor.apply_chat_template(
            [{"role": "user", "content": content}],
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
            enable_thinking=False,
        ).to(self.model.device)

    def choice_probs(self, content: list[dict], candidates: list[str]) -> dict[str, float]:
        """Probability of each candidate as the first token of the reply."""
        tokenizer = self.processor.tokenizer
        ids = [tokenizer.encode(c, add_special_tokens=False)[0] for c in candidates]
        assert len(set(ids)) == len(ids), f"candidates share a first token: {candidates}"
        with self.torch.inference_mode():
            logits = self.model(**self._inputs(content), logits_to_keep=1).logits[0, -1]
        probs = self.torch.softmax(logits[ids].float(), dim=0).tolist()
        return dict(zip(candidates, probs))

    def generate(self, content: list[dict], max_new_tokens: int = 512) -> str:
        inputs = self._inputs(content)
        with self.torch.inference_mode():
            output = self.model.generate(
                **inputs, max_new_tokens=max_new_tokens, do_sample=False
            )
        new = output[0, inputs["input_ids"].shape[1] :]
        return self.processor.decode(new, skip_special_tokens=True).strip()
