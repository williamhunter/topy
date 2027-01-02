# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.7.0] - 2027-01-02
### Added
- Add `create_3d_surface`, which saves the closed surface of a 3D result as a
3MF or STL file, for 3D printing and CAD. The final result of a 3D problem is now
also saved as a 3MF file. The surface can be smoothed with the `smooth` keyword.
- Print the volume fraction that was specified, and that of the elements and of
the outline (2D) or surface (3D) of the final result. `create_2d_dxf` and
`create_3d_surface` also return it.
- Add `create_grid_msh`, which saves the starting grid of a 2D or 3D problem as a
Gmsh MSH file, to find node and element numbers.
- Solve a TPD file from any folder with `python -m topy <filename>.tpd`.
### Changed
- ToPy now requires Python 3.11 or newer. Python 3.9 and 3.10 no longer get security
updates.
### Deprecated
- `create_2d_msh` and `create_3d_msh`, use `create_grid_msh` instead. They still
work, but will be removed in future. `create_msh` is for results and stays.

## [v0.6.0] - 2026-12-31
### Added
- Add `create_2d_dxf`, which saves the outline of a 2D result as a DXF file for
use in CAD. The final result of a 2D problem is now also saved as a DXF file.
- Add `create_msh`, which saves the whole mesh of a 2D or 3D result, with the
densities, as a Gmsh MSH file. The final result is now also saved as an MSH file
(#56).
### Changed
- Stop with an error if a keyword is used more than once in a TPD file. Only the
last one was used.
- Stop with an error if only some of `P_MAX`, `P_HOLD`, `P_INCR` and `P_CON` are
specified, since they only work together. This is also the case for `Q_MAX`,
`Q_HOLD`, `Q_INCR` and `Q_CON`.
### Fixed
- The penalty factors now reach `P_MAX` and `Q_MAX`. They stopped one increment
short, for example at 2.8 instead of 3. Results of problems that use these
keywords will differ from those of earlier versions.

## [v0.5.1] - 2026-12-31
### Changed
- Move `template.tpd` to the `docs/` directory, since it is not meant to be run.
### Removed
- Remove `topy/data/recreate_all.py`, it did not work. ToPy creates missing
element stiffness matrices when it is imported.
### Fixed
- Stop with an error if a value in a TPD file cannot be read, for example if
commas are used instead of semicolons. Such values were ignored (#16).
- Stop with an error if a keyword is unknown, for example because it is
misspelt. Such keywords were ignored. This is also the case for a config
dictionary, which can thus not contain any other entries.
- Stop with an error if there is only a space between two numbers in a TPD
file. '31 65' was read as '3165'.
- `minimal.tpd` could not be loaded and `template.tpd` had some mistakes.
### Security
- The value of `ELEM_K` was run as Python code, so a TPD file from someone else
could run anything on your computer. It must now be the name of an element.

## [v0.5.0] - 2026-12-30
### Added
- Add `pytest` module that tests all examples in the `examples/` directory.
- Add GitHub action to trigger `pytest` on pull request and push to `master`.
- Add GitHub action to upload package to PyPI on release.
- Add `tests/test_reference.py`, which checks results against those of the
original Python 2.7 and Pysparse version.
### Changed
- ToPy now requires Python 3. Pysparse is replaced by SciPy: SuperLU for 2D and
SSOR preconditioned conjugate gradients for 3D, as before.
### Fixed
- The solid-void fraction was always reported as 0 (or 1), because of integer
division in Python 2.
- Use `'Agg'` backend in matplotlib if no display was detected.
### Refactored
- Use `setuptools` instead of `distutils` for setup.
- Use `python3` compatible code in various functions.
- Rename `CHANGES.md` to `CHANGELOG.md`.

## [v0.3.2]
### Added
- Speed improvements, some refactoring, new functionality -
by Ivan Sosnovik

## [v0.2.3]
### Added
- Added create_2d_msh function to visualisation.py, see 2D problems
Tutorial 1 for an explanation of how it is used.

## [v0.2.2]
### Refactored
- Cleaned up by moving ToPy source code files to their own directory
- Added a docs folder and added master's dissertation to it
- Deleted a few files that weren't needed (such as MS sln file)
- Fixed a few typos in READMEs and INSTALL

## [v0.2.1]
### Refactored
- Moved ToPy from Google Code to GitHub.
- Updated files, moved a few things around, renamed/deleted a few, etc.
No changes to the core.

## [v0.1.1]
### Fixed
- SymPy related: All *_K.py files in data directory, corrected
TypeError: 'Symbol' object is not iterable
