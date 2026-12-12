"""Use an A100 BF16 GEMM for compute-heavy NVFP4 dense prefill only."""
import hashlib
from pathlib import Path
import sysconfig

path = Path(sysconfig.get_paths()["purelib"]) / "vllm/model_executor/kernels/linear/nvfp4/marlin.py"
source = path.read_text()
expected = "48eeb99f1211607777530f7333f7ad16d7c427a6ce56e6777e4428bc987ea645"
assert hashlib.sha256(source.encode()).hexdigest() == expected, "unrecognized vLLM source"
anchor = "    return _raon_eligible(layer, min_rows)\n\n\ndef _raon_eligible"
replacement = """    if (
        weight.is_cuda
        and current_platform.is_device_capability((8, 0), device_id=weight.device.index)
        and min(layer.input_size_per_partition, layer.output_size_per_partition) >= 256
    ):
        min_rows = 256
    return _raon_eligible(layer, min_rows)


def _raon_eligible"""
assert source.count(anchor) == 1
source = source.replace(anchor, replacement)
source = source.replace("for capability in ((10, 3), (11, 0))", "for capability in ((8, 0), (10, 3), (11, 0))")
anchor = "        return result\n\n    def apply_weights("
replacement = """        if current_platform.is_device_capability((8, 0), device_id=device.index):
            generator = torch.Generator(device=device).manual_seed(127719)
            inputs = torch.randn(256, size_k, device=device, dtype=torch.bfloat16,
                                 generator=generator)
            reference = self._apply_marlin(layer, inputs, None).float()
            actual = torch.matmul(inputs, result).float()
            relative_l2 = ((reference - actual).norm() / reference.norm().clamp_min(1e-12)).item()
            if not (relative_l2 <= 0.015):
                raise RuntimeError(f"A100 dense projection failed validation: {relative_l2}")
            logger.info("A100 dense prefill validated k=%d n=%d relative_l2=%.6g bytes=%d",
                        size_k, size_n, relative_l2, result.numel() * result.element_size())
        return result

    def apply_weights("""
assert source.count(anchor) == 1
path.write_text(source.replace(anchor, replacement))
