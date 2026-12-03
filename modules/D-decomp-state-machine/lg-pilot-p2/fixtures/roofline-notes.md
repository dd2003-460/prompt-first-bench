# Roofline notes
Arithmetic intensity (AI) = FLOPs / bytes moved.
Roofline knee: AI_knee = peak_FLOPS / bandwidth.
Below the knee the kernel is memory-bound; above it compute-bound.
MFU = achieved_FLOPs / (peak_FLOPS * wall_time).
