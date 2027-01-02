# Requirements
ToPy requires Python 3.11 or newer, on Windows, Linux or Mac. Download Python from
the official Python site.

ToPy depends on the following packages, which are installed automatically when
you install ToPy:
1. NumPy
2. SciPy (1.12 or newer)
3. matplotlib
4. ContourPy
5. SymPy
6. PyVTK

ToPy used to depend on Pysparse, which only works with Python 2. It now uses SciPy
instead. If you still need Python 2, use the
[0.4.1 release](https://github.com/williamhunter/topy/releases/tag/0.4.1).

# Installing ToPy
Clone the repository, or download and unzip it, then `cd` into the 'topy'
directory (where 'setup.py' is located):

	git clone https://github.com/williamhunter/topy.git
	cd topy

Create a virtual environment, which keeps ToPy's dependencies separate from your
other Python packages:

	python -m venv env

Activate it on Windows (PowerShell):

	env\Scripts\Activate.ps1

or on Linux/Mac:

	source env/bin/activate

Then install ToPy:

	pip install .

If there aren't any errors, then ToPy is installed. Congratulations!

# Running the tests
This is optional. In the 'topy' directory, type:

	pip install pytest pytest-benchmark
	pytest

This takes a few minutes. It checks ToPy's results against those of the original
Python 2.7 version and solves some of the problems in the 'examples' folder. Use
`pytest -m slow` to solve the others, which can take many hours.

# Getting started
See https://github.com/williamhunter/topy/wiki/Tutorials

# First run of ToPy
## Element stiffness matrices
The first time you run ToPy after a new install you'll see the
following in your terminal:

	It seems as though all or some of the element stiffness matrices
	do not exist. Creating them...
	This is usually only required once and may take a few minutes.
	SymPy is integrating: K for Q4bar...
	Created C:\Users\William\Programming\ToPy\topy\data\Q4bar.K (stiffness matrix).
	SymPy is integrating: K for Q4...
	Created C:\Users\William\Programming\ToPy\topy\data\Q4.K (stiffness matrix).
	SymPy is integrating: K for Q5B...
	Created C:\Users\William\Programming\ToPy\topy\data\Q5B.K (stiffness matrix).
	SymPy is integrating: K for Q4T...
	Created C:\Users\William\Programming\ToPy\topy\data\Q4T.K (stiffness matrix).
	SymPy is integrating: K for H8...
	Created C:\Users\William\Programming\ToPy\topy\data\H8.K (stiffness matrix).
	SymPy is integrating: K for H18B...
	Created C:\Users\William\Programming\ToPy\topy\data\H18B.K (stiffness matrix).
	SymPy is integrating: K for H8T...
	Created C:\Users\William\Programming\ToPy\topy\data\H8T.K (stiffness matrix).

You won't (shouldn't) see it again, even if ToPy is updated, since these
files shouldn't need to change. You can create the stiffness matrices without
solving a problem by simply running 'optimise.py' in the 'scripts' folder.

--

William Hunter
Created: 2017-08-21
Last update: 2026-12-31
