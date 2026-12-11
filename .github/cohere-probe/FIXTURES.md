# Speech fixtures

The language probe fetches the first numbered test utterance for each selected
locale from [FluidInference/fleurs-full](https://huggingface.co/datasets/FluidInference/fleurs-full/tree/1cca811bb8ea4d370345f108f00518167040282c),
a repackaging of [Google FLEURS](https://huggingface.co/datasets/google/fleurs).
FLEURS is by Conneau et al. (2022), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The recordings and
reference sentences are used as published. The score compares case-folded
letters and digits after Unicode NFKC normalization. One example per language
is a pipeline check, not a language-wide accuracy benchmark.
