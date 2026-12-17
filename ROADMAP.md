# Roadmap

This repository maintains the 0.3.x document format, core checker and office-action tools.

The office-action layer is being rebuilt in private development. Whether and when any of that
work is published here is undecided. Compatibility with 0.3.x is not promised.

Outside [test_conf.py](tests/test_conf.py), the [test fixture](tests/conftest.py)
changes the shipped defaults. It disables the integrity threshold and treats
persuasion refusals as errors. The [studies](studies/README.md) preserve the versions used for measurements.

## Using 0.3.x

Treat the Python interfaces, record files and reports as version-specific.
Pin the version you use and keep the inputs, verdicts and reports together.
Recheck your examples before upgrading.
