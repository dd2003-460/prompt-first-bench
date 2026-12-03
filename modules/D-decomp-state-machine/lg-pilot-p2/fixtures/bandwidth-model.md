# Bandwidth model
HBM3 effective bandwidth = pins * rate / 8 * efficiency.
Bytes per element = dtype_bits / 8.
Total bytes moved = sum over tensors of (elements * bytes_per_element * passes).
