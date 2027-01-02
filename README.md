![pytest](https://github.com/williamhunter/topy/actions/workflows/pytest.yml/badge.svg?branch=master)

# ToPy
<div align="center">
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/topy_logo3d.png" width="400">
</div>

ToPy is topology optimization in Python. You give it an area or a volume, the loads, the supports and how much material
it may use, and it finds where to put the material. It can solve three types of problems, in 2D and 3D:
- **Structures**: the stiffest structure (minimum compliance)
- **Mechanisms**: a flexible part that turns an input force into a movement somewhere else
- **Heat conduction**: the best layout of a conducting material

You describe a problem in a simple text file, so you don't need to know much programming. The result can be opened in a
CAD package or 3D printed.

<div align="left">
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/beam_2d_reci_gsf.gif" width=40%>
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/inverter_2d_eta03.gif" width=30%>
	<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/t-piece_2d_Q4_eta04_gsf.gif" width=20%>
</div>

## Install
You need [Python](https://www.python.org/downloads/) 3.11 or newer. Then type this in a terminal:

```bash
pip install topology-optimization
```

**NOTE**: Don't use `pip install topy`, that is a different project.

New to Python? Follow [Getting started](https://github.com/williamhunter/topy/wiki/Getting-started) instead, it explains
each step. To install ToPy from its source code, see
[INSTALL](https://github.com/williamhunter/topy/blob/master/INSTALL.md).

## Your first result
This is half of a beam with a load in the middle. The left side is the middle of the beam, and the right side rests on a
support.

**1.** Copy this into a text file and save it as `my_beam.tpd`. ToPy ignores everything after a `#`.

```
[ToPy Problem Definition File v2007]

PROB_NAME: my_beam      # the result files get this name
PROB_TYPE: comp         # find the stiffest structure (minimum compliance)

NUM_ELEM_X: 60          # the size of the area, in elements
NUM_ELEM_Y: 20
NUM_ELEM_Z: 0           # 0 for 2D
VOL_FRAC: 0.5           # use material in half of the area

FXTR_NODE_X: 1|21       # nodes 1 to 21 (left side) can't move in X
FXTR_NODE_Y: 1281       # node 1281 (bottom right corner) can't move in Y
LOAD_NODE_Y: 1          # the load is at node 1 (top left corner)
LOAD_VALU_Y: -1         # and points down

ELEM_K: Q4              # element type for 2D
DOF_PN: 2               # degrees of freedom per node, 2 for 2D
FILT_RAD: 1.5           # filter radius, keeps the result free of checkerboards
ETA: 0.5                # the last three are settings for the solver
P_FAC: 3
NUM_ITER: 50            # stop after 50 iterations
```

**2.** Open a terminal in the same folder and type:

```bash
python -m topy my_beam.tpd
```

The first time, ToPy takes up to a minute longer to prepare its element data. After that, this problem takes a few
seconds.

**3.** Open `my_beam_050.png` in the new `iterations` folder:

<img src="https://raw.githubusercontent.com/williamhunter/topy/master/imgsrc/my_beam_050.png" width="400">

Black is material and white is empty. The same folder has an image of each iteration, and the final result as a DXF file
for CAD and as a [Gmsh](https://gmsh.info) file. For 3D problems you get a 3MF file, for CAD and 3D printing.

## Where to next
The [wiki](https://github.com/williamhunter/topy/wiki) is the manual:

| I want to | Go to |
|:----------|:------|
| understand this example and install everything I need | [Getting started](https://github.com/williamhunter/topy/wiki/Getting-started) |
| solve my own problem | [Tutorials](https://github.com/williamhunter/topy/wiki/Tutorials) |
| use the result in CAD, or print it | [Results](https://github.com/williamhunter/topy/wiki/Results) |
| see other problems | [Examples](https://github.com/williamhunter/topy/wiki/Examples-of-ToPy-results) and the [examples folder](https://github.com/williamhunter/topy/tree/master/examples) |
| look up a keyword | [Keyword reference](https://github.com/williamhunter/topy/wiki/Help) |

## Use ToPy in a Python script
Do this if you want to solve many variations of a problem, or work with the result in Python:

```python
import topy

t = topy.Topology()
t.load_tpd_file('my_beam.tpd')
t.set_top_params()
topy.optimise(t)

print(t.desvars)  # the density of each element, from 0 (empty) to 1 (solid)
```

You can also define the problem in Python instead of in a TPD file, with the same keywords:

```python
import topy

config = {
    'PROB_NAME': 'my_beam',
    'PROB_TYPE': 'comp',
    'NUM_ELEM_X': 60,
    'NUM_ELEM_Y': 20,
    'NUM_ELEM_Z': 0,
    'VOL_FRAC': 0.5,
    'FXTR_NODE_X': range(1, 22),  # nodes 1 to 21
    'FXTR_NODE_Y': 1281,
    'LOAD_NODE_Y': 1,
    'LOAD_VALU_Y': -1,
    'ELEM_K': 'Q4',
    'DOF_PN': 2,
    'FILT_RAD': 1.5,
    'ETA': 0.5,
    'P_FAC': 3,
    'NUM_ITER': 50,
}
t = topy.Topology(config=config)
t.set_top_params()
topy.optimise(t)
```

## ToPy and Python 2
ToPy is fairly old. I started working on it in 2005 and finished it around 2009, so it was written for Python 2 and
Pysparse. The latest version uses SciPy instead of Pysparse and no longer works with Python 2. If you still need
Python 2, use the [0.4.1 release](https://github.com/williamhunter/topy/releases/tag/0.4.1) with the Anaconda Python
distribution.

## How to cite ToPy
If you've used ToPy in your research work or find it useful in any way, please consider to cite:
```
@misc{Hunter2007william,
  author = {Hunter, William and others},
  title = {ToPy - Topology optimization with Python},
  year = {2017},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/williamhunter/topy}},
  }
```
