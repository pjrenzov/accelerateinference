"""Register segmented graphs only for launch-bound mixed steps on this Raon deployment."""
import hashlib
from pathlib import Path
import sysconfig

path = Path(sysconfig.get_paths()["purelib"]) / "vllm/v1/cudagraph_dispatcher.py"
source = path.read_text()
needle = """                self.add_cudagraph_key(cudagraph_mode.mixed_mode(), batch_desc)
"""
replacement = """                # Large mixed batches already amortize launches. Leaving them eager
                # avoids reserving segmented graphs for all high-token buckets.
                if cudagraph_mode.mixed_mode() == CUDAGraphMode.PIECEWISE and bs > 32:
                    continue
                self.add_cudagraph_key(cudagraph_mode.mixed_mode(), batch_desc)
"""
assert hashlib.sha256(source.encode()).hexdigest() == "51f632753af729aeee6ce4a802d9d74b64f22eef02a524f36e2a24b07ef0cf63"
assert source.count(needle) == 1
path.write_text(source.replace(needle, replacement))
