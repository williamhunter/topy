"""
# =============================================================================
# Functions in order to visualise 2D and 3D NumPy arrays.
# =============================================================================
"""
import os
import sys
from datetime import datetime
from functools import lru_cache
from zipfile import ZIP_DEFLATED, ZipFile

from contourpy import contour_generator
from numpy import (arange, asarray, bincount, column_stack, concatenate, cross, full, hstack,
                   indices, pad, roll, savetxt, sort, sqrt, unique, unravel_index, where, zeros)
from pyvtk import CellData, LookupTable, Scalars, UnstructuredGrid, VtkData

# Instruct matplotlib to use the 'Agg' if no display was detected, as matplotlib uses a GUI by default.
#   From: https://stackoverflow.com/a/8258144/9954163.
if not os.environ.get("DISPLAY"):
    import matplotlib
    matplotlib.use('Agg')
from pylab import axis, close, cm, figure, imshow, savefig, title

__all__ = ['create_2d_imag', 'create_2d_dxf', 'create_3d_geom', 'create_3d_surface', 'node_nums_2d', 'node_nums_3d',
'create_2d_msh','create_3d_msh', 'create_msh']

def create_2d_imag(x, **kwargs):
    """
    Create an image from a 2D NumPy array (using Matplotlib commands).

    Takes a 2D array as argument and saves it as an image. Each value in the
    array is represented by a square and the 'transparency' of each square
    is determined by the value of the array entry, which must vary between 0.0
    and 1.0. A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the
    filename unless the function is called with the time='none' keyword
    argument. Default image type is PNG, other types as per Matplotlib.

    INPUTS:
        x -- M-by-N array (rows x columns)

    OUTPUTS:
        <filename>.png

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'.
        filetype -- The visualisation file type, see above.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        title -- Plot title, useful for iteration info.

    EXAMPLES:
        >>> create_2d_imag(x, iternum=12, prefix='mbb_beam')
        >>> create_2d_imag(x)
        >>> create_2d_imag(x, prefix='test', filetype='pdf', time='none')

    """
    # ====================================
    # === Start of Matplotlib commands ===
    # ====================================
    # x = flipud(x) #  Check your matplotlibrc file; might plot upside-down...
    figure() # open a figure
    if 'title' in kwargs:
        title(kwargs['title'])
        imshow(-x, cmap=cm.gray, aspect='equal', interpolation='nearest')
    imshow(-x, cmap=cm.gray, aspect='equal', interpolation='nearest')
    axis('off')
    # ==================================
    # === End of Matplotlib commands ===
    # ==================================

    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_2d', 'nin', '_' + _timestamp(), 'png']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the domain as image:
    savefig(fname, bbox_inches='tight')
    close() # close the figure

def create_2d_dxf(x, **kwargs):
    """
    Create a DXF file with the outline of a 2D NumPy array, for use in CAD.

    Takes a 2D array as argument and saves the outline of the solid region, and
    of the holes in it, as closed polylines. The outline is smooth, i.e., it
    does not follow the edges of the elements, thus small details (about one
    element in size) may disappear. The upper left corner of the domain is at
    (0, 0), as for 'create_2d_msh', and each element is a 1x1 square, unless the
    'scale' keyword argument is used. DXF files of this version (R12) have no
    units. A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the filename
    unless the function is called with the time='none' keyword argument.

    Returns the volume fraction, i.e., the area inside the outline divided by
    that of the whole domain. It usually differs a bit from that of the elements.

    INPUTS:
        x -- M-by-N array (rows x columns)

    OUTPUTS:
        <filename>.dxf

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        dir -- The directory in which to save the file.
        scale -- The size of an element; default is 1.

    EXAMPLES:
        >>> create_2d_dxf(x, iternum=12, prefix='mbb_beam')
        >>> create_2d_dxf(x, prefix='test', time='none', scale=5)

    """
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_2d', 'nin', '_' + _timestamp(), 'dxf']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the outline:
    scale = kwargs.get('scale', 1)
    loops = _outline_2d(x)
    _write_dxf([loop * scale for loop in loops], fname)
    # Holes run in the opposite direction, thus their areas are subtracted:
    area = sum((a * roll(b, -1) - b * roll(a, -1)).sum() / 2 for a, b in (loop.T for loop in loops))
    return abs(area) / asarray(x).size

def create_3d_geom(x, **kwargs):
    """
    Create 3D geometry from a 3D NumPy array.

    Takes a 3D array as argument and saves it as geometry. Each value in the
    array is represented by a 1x1x1 cube and the colour of each cube is
    determined by the value of the array entry, which must vary between 0.0 and
    1.0. Array entries with values below THRESHOLD are culled from the geometry
    (see source for details). A 'dd-mm-yyyy-HHhMM' timestamp is automatically
    added to the filename unless the function is called with the time='none'
    keyword argument. Default, and only file type, is legacy VTK unstructured
    grid file ('vtk' extension); it does not have to be specified.

    INPUTS:
        x -- K-by-M-by-N array (depth x rows x columns)

    OUTPUTS:
        <filename>.<type>

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_3d'.
        filetype -- The visualisation file type, see above.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.

    EXAMPLES:
        >>> create_3d_geom(x, iternum=12, prefix='mbb_beam')
        >>> create_3d_geom(x)
        >>> create_3d_geom(x, time='none')

    """
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_3d', 'nin', '_' + _timestamp(), 'vtk']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the domain as geometry:
    _write_geom(x, fname)

def create_3d_surface(x, **kwargs):
    """
    Create a file with the surface of a 3D NumPy array, for 3D printing and CAD.

    Takes a 3D array as argument and saves the closed surface of the solid
    region, and of the voids inside it, as triangles. The surface is where the
    density is 0.5. It does not follow the faces of the elements, thus corners
    are cut off and thin members lose some material. Solid elements that share
    an edge are joined, those that share only a corner are not. The position is
    the same as for 'create_msh' (negative Y is down) and each element is a
    1x1x1 cube, unless the 'scale' keyword argument is used. No file is saved if
    there is no solid region. A 'dd-mm-yyyy-HHhMM' timestamp is automatically
    added to the filename unless the function is called with the time='none'
    keyword argument.

    Returns the volume fraction, i.e., the volume inside the surface divided by
    that of the whole domain. It usually differs from that of the elements.

    INPUTS:
        x -- K-by-M-by-N array (depth x rows x columns)

    OUTPUTS:
        <filename>.<type>

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_3d'.
        filetype -- '3mf' (the default), which is in millimetres, or 'stl',
                    which has no units.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        dir -- The directory in which to save the file.
        scale -- The size of an element; default is 1.
        smooth -- The number of times to smooth the surface, for example 10;
                  default is 0. Flat faces at the domain's edge stay flat.
                  Members become thinner, those that are one element thick may
                  almost disappear, so check the volume fraction.

    EXAMPLES:
        >>> create_3d_surface(x, iternum=12, prefix='mbb_beam')
        >>> create_3d_surface(x, prefix='test', filetype='stl', time='none', scale=5)

    """
    writers = {'3mf': _write_3mf, 'stl': _write_stl}
    filetype = kwargs.get('filetype', '3mf')
    if filetype not in writers:
        raise ValueError("The file type must be '3mf' or 'stl', not '%s'." % filetype)
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_3d', 'nin', '_' + _timestamp(), filetype]
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the surface:
    points, triangles = _surface_3d(x)
    if not len(triangles):
        print('No surface saved, there are no densities of 0.5 and higher.')
        return 0.0
    nelz, nely, nelx = asarray(x).shape
    points = _smooth(points, triangles, (nelx, -nely, nelz), kwargs.get('smooth', 0))
    writers[filetype](points * kwargs.get('scale', 1), triangles, fname)
    # The volume is the sum of those between the origin and each triangle:
    a, b, c = (points[corner] for corner in triangles.T)
    return (a * cross(b, c)).sum() / 6 / (nelx * nely * nelz)

def create_2d_msh(nelx, nely, fname):
    """
    Create a 2d Gmsh MSH ASCII file by specifying the number of elements in the
    X and Y direction. View the resultant file with Gmsh.

    INPUTS:
        nelx -- The number of elements in the x direction.
        nely -- The number of elements in the y direction.
        fname -- The file name (a string) of the Gmsh MSH output file.

    OUTPUTS:
        <filename>.msh

    EXAMPLES:
        >>> create_2d_msh(4, 7, 'my2dmesh') # creates 'my2dmesh.msh'

    """
    # Gmsh strings for MSH file
    MSH_header = '$MeshFormat\n2.2 0 8\n$EndMeshFormat\n'
    MSH_nodes = ['$Nodes\n', '$EndNodes\n']
    MSH_elements = ['$Elements\n', '$EndElements\n']

    # Total number of nodes in mesh
    nnodes = (nelx + 1) * (nely + 1)
    # x and y coordinates of elements
    xcoords = arange(nelx + 1)
    ycoords = - arange(nely + 1)
    # Total number of elements
    nelms = nelx * nely

    # Open, write and close the MSH file
    with open(fname + '.msh', 'w') as outputfile:
        # MSH header
        outputfile.write(MSH_header)
        # MSH nodes
        outputfile.write(MSH_nodes[0])
        outputfile.write(str(nnodes)+'\n')
        nodenum = 1
        for x in xcoords:
            for y in ycoords:
                outputfile.write(str(nodenum))
                outputfile.write(' ' + str(x) + ' ' + str(y) + ' 0' + '\n')
                nodenum = nodenum + 1
        outputfile.write(MSH_nodes[1])
        # MSH elements
        outputfile.write(MSH_elements[0])
        outputfile.write(str(nelms)+'\n')
        # elm-number elm-type number-of-tags < tag > ... node-number-list
        for elem in arange(1, nelms + 1):
            outputfile.write(str(elem) + ' 3 0 ') # 3 is a 4-node quadrangle
            nn = node_nums_2d(nelx, nely, elem)
            outputfile.write(str(nn[0]) + ' ' + str(nn[1]) + ' ' + str(nn[3]) + ' ' + str(nn[2]) + '\n')
        outputfile.write(MSH_elements[1])

def create_3d_msh(nelx, nely, nelz, fname):
    """
    Create a 3d Gmsh MSH ASCII file by specifying the number of elements in the
    X, Y and Z direction. View the resultant file with Gmsh.

    INPUTS:
        nelx -- The number of elements in the x direction.
        nely -- The number of elements in the y direction.
        nelz -- The number of elements in the z direction.
        fname -- The file name (a string) of the Gmsh MSH output file.

    OUTPUTS:
        <filename>.msh

    EXAMPLES:
        >>> create_3d_msh(4, 5, 6, 'my3dmesh') # creates 'my3dmesh.msh'

    """
    # Gmsh strings for MSH file
    MSH_header = '$MeshFormat\n2.2 0 8\n$EndMeshFormat\n'
    MSH_nodes = ['$Nodes\n', '$EndNodes\n']
    MSH_elements = ['$Elements\n', '$EndElements\n']

    # Total number of nodes in mesh
    nnodes = (nelx + 1) * (nely + 1) * (nelz + 1)
    # x, y and z coordinates of elements
    xcoords = arange(nelx + 1)
    ycoords = - arange(nely + 1)
    zcoords = arange(nelz + 1)
    # Total number of elements
    nelms = nelx * nely * nelz

    # Open, write and close the MSH file
    with open(fname + '.msh', 'w') as outputfile:
        # MSH header
        outputfile.write(MSH_header)
        # MSH nodes
        outputfile.write(MSH_nodes[0])
        outputfile.write(str(nnodes) + '\n')
        nodenum = 1
        for z in zcoords:
            for x in xcoords:
                for y in ycoords:
                    outputfile.write(str(nodenum))
                    outputfile.write(' ' + str(x) + ' ' + str(y) + ' ' + str(z) + '\n')
                    nodenum = nodenum + 1
        outputfile.write(MSH_nodes[1])
        # MSH elements
        outputfile.write(MSH_elements[0])
        outputfile.write(str(nelms)+'\n')
        # elm-number elm-type number-of-tags < tag > ... node-number-list
        for elem in arange(1, nelms + 1):
            outputfile.write(str(elem) + ' 5 0 ') # 5 is a 8-node hexahedron
            nn = node_nums_3d(nelx, nely, nelz, elem)
            outputfile.write(str(nn[0]) + ' ' + str(nn[1]) + ' ' + str(nn[3]) + ' ' + str(nn[2]) + ' ' + \
                             str(nn[4]) + ' ' + str(nn[5]) + ' ' + str(nn[7]) + ' ' + str(nn[6]) + '\n')
        outputfile.write(MSH_elements[1])

def create_msh(x, **kwargs):
    """
    Create a Gmsh MSH file of a 2D or 3D NumPy array, with the densities.

    Takes a 2D or 3D array as argument and saves the whole mesh, i.e., all the
    elements, also those without material. The elements are in two physical
    groups, 'solid' (a density of 0.5 and higher) and 'void', and the density of
    each element is saved as well. Nodes and elements are numbered as in ToPy,
    see 'node_nums_2d' and 'node_nums_3d'. Each element is a 1x1 square or 1x1x1
    cube, unless the 'scale' keyword argument is used. The file type is MSH 2.2
    (ASCII). A 'dd-mm-yyyy-HHhMM' timestamp is automatically added to the
    filename unless the function is called with the time='none' keyword argument.

    INPUTS:
        x -- M-by-N array (rows x columns) or
             K-by-M-by-N array (depth x rows x columns)

    OUTPUTS:
        <filename>.msh

    OPTIONAL INPUTS (keyword arguments):
        prefix -- A user given prefix for the file name; default is 'topy_2d'
                  or 'topy_3d'.
        iternum -- A number that will be appended after the filename; default
                   is 'nin'.
        time -- If 'none', then NO timestamp will be added.
        dir -- The directory in which to save the file.
        scale -- The size of an element; default is 1.

    EXAMPLES:
        >>> create_msh(x, iternum=12, prefix='mbb_beam')
        >>> create_msh(x, prefix='test', time='none', scale=5)

    """
    x = asarray(x, dtype=float)
    # Set the filename component defaults:
    keys = ['dflt_prefix', 'dflt_iternum', 'dflt_timestamp', 'dflt_filetype']
    values = ['topy_%dd' % x.ndim, 'nin', '_' + _timestamp(), 'msh']
    fname_dict = dict(list(zip(keys, values)))
    # Change the default filename based on keyword arguments, if necessary:
    fname = _change_fname(fname_dict, kwargs)
    # Save the mesh:
    _write_msh(x, fname, kwargs.get('scale', 1))

def node_nums_2d(nelx, nely, en):
    """
    Return the node numbers of an element in 2D space as an array given the
    domain's dimensions and the element's number (en). Numbering starts at one,
    then column-wise from top left corner in the negative y-axis direction.
    See 4-element example below:

    Y
    |
    +---X

    1---4---7---
    | 1 | 3 |
    2---5---8---
    | 2 | 4 |
    3---6---9---
    |   |   |

    EXAMPLES:
        >>> _node_nums_2d(2, 2, 4)
        array([5, 6, 8, 9])

    """
    if en > nelx * nely:
        raise Exception('Mesh does not contain specified element number.')
    inn = asarray([0, 1, nely + 1, nely + 2]) #  initial node numbers
    nn = inn + (en + (en - 1) // nely) #  the element's node numbers
    return nn

def node_nums_3d(nelx, nely, nelz, en):
    """
    Return the node numbers of an element in 3D space as an array given the
    domain's dimensions and the element's number (en). Numbering starts at one,
    then columnwise from top left corner in the negative y-axis direction
    (z-axis points out of the screen). See 2-element example below:

       Y
       |
       +---X
      /
     Z

        1---3---5
       /|  /|  /|
      / 2-/-4-/-6
     7-/-9-/-11/
     |/  |/  |/
     8---10--12

    EXAMPLES:
        >>> node_nums_3d(4, 3, 2, 17)
        array([26, 27, 30, 31, 46, 47, 50, 51])
        >>> node_nums_3d(2,1,1,2)
        array([ 3,  4,  5,  6,  9, 10, 11, 12])
    """
    xygridsize = nelx * nely
    if en > nelx * nely * nelz:
        raise Exception('Mesh does not contain specified element number.')
    pen = en % (xygridsize) #  projected element number on rearmost face
    if pen == 0:
        pen = xygridsize

    nnzero = node_nums_2d(nelx, nely, pen) #  node numbers at rearmost face
    zinc = (en - 1) // xygridsize * (nelx + 1) * (nely + 1)
    nnr = nnzero + zinc
    nnf = nnr + (nelx + 1) * (nely + 1)
    nn = hstack( (nnr, nnf) )
    return nn

# =====================================
# === Private functions and helpers ===
# =====================================
def _change_fname(fd, kwargs):
    # Default file name:
    filename = fd['dflt_prefix'] + '_' + fd['dflt_iternum'] + \
    fd['dflt_timestamp'] + '.' + fd['dflt_filetype']

    # This is not pretty but it works...
    if 'prefix' in kwargs:
        filename = filename.replace(fd['dflt_prefix'], kwargs['prefix'])
    if 'iternum' in kwargs:
        fixed_iternum = _fixiternum(str(kwargs['iternum']))
        filename = filename.replace(fd['dflt_iternum'], fixed_iternum)
    if 'filetype' in kwargs:
        ftype = kwargs['filetype']
        filename = filename.replace(fd['dflt_filetype'], ftype)
    if 'time' in kwargs:
        filename = filename.replace(fd['dflt_timestamp'], '')
    if 'dir' in kwargs:
        dir = kwargs['dir']
        if not  dir[-1] == '/':
            dir = dir + '/'
        filename = dir + filename

    return filename

def _write_geom(x, fname):
    '''
    Determines what geometry format (file type) to create.
    '''
    if fname.endswith('vtk', -3):
        _write_legacy_vtu(x, fname)
    else:
        print('Other file formats not implemented, only legacy VTK.')
        #_write_vrml2(x, fname) # future

def _write_legacy_vtu(x, fname):
    """
    Write a legacy VTK unstructured grid file.

    """
    # Lower bound value used for pixel/voxel culling, any value below this
    # value won't be plotted. Should be same as VOID's value in 'topology.py'.
    THRESHOLD = 0.001

    # Voxel local points relative to its centre of geometry:
    voxel_local_points = asarray([[-1,-1,-1],[ 1,-1,-1],[-1, 1,-1],[ 1, 1,-1],
                                [-1,-1, 1],[ 1,-1, 1],[-1, 1, 1],[ 1, 1, 1]])\
                                  * 0.5 # scaling
    # Voxel world points:
    points = []
    # Culled input array -- as list:
    xculled = []

    try:
        depth, rows, columns = x.shape
    except ValueError:
        sys.exit('Array dimensions not equal to 3, possibly 2-dimensional.\n')

    for i in range(depth):
        for j in range(rows):
            for k in range(columns):
                if x[i,j,k] > THRESHOLD:
                    xculled.append(x[i,j,k])
                    points += (voxel_local_points + [i,j,k]).tolist()

    voxels = arange(len(points)).reshape(len(xculled), 8).tolist()
    topology = UnstructuredGrid(points, voxel = voxels)
    file_header = \
    'ToPy data, created '\
    + str(datetime.now()).rsplit('.')[0]
    scalars = CellData(Scalars(xculled, name='Densities', lookup_table =\
    'default'))
    vtk = VtkData(topology, file_header, scalars)
    vtk.tofile(fname, 'binary')

def _outline_2d(x):
    """
    Return a list with the closed outlines, each an array of (x, y) points, of
    the regions with a density of 0.5 and higher.

    """
    # The density at each node is the average of the elements around it. Repeat
    # the elements at the edge, so that the outline includes the domain's edge:
    x = pad(asarray(x, dtype=float), 1, mode='edge')
    nodes = (x[:-1, :-1] + x[1:, :-1] + x[:-1, 1:] + x[1:, 1:]) / 4
    # The densities are never higher than 1, thus 2 for the upper level:
    regions = contour_generator(z=nodes, fill_type='OuterOffset').filled(0.5, 2)
    outlines = []
    for points, offsets in zip(*regions):
        for start, end in zip(offsets[:-1], offsets[1:]):
            # Last point is the same as the first, positive Y is up:
            loop = points[start:end - 1] * (1, -1) + 0.0
            # Remove points along straight lines:
            a = loop - roll(loop, 1, axis=0)
            b = roll(loop, -1, axis=0) - loop
            loop = loop[abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1e-9]
            if len(loop) > 2:
                outlines.append(loop)
    return outlines

def _write_dxf(loops, fname):
    """
    Write closed polylines to a DXF file (R12, which most CAD packages read).

    """
    # A DXF file consists of pairs of lines, a group code and its value:
    dxf = [(0, 'SECTION'), (2, 'HEADER'), (9, '$ACADVER'), (1, 'AC1009'),
           (0, 'ENDSEC'), (0, 'SECTION'), (2, 'ENTITIES')]
    for loop in loops:
        # 8 = layer, 66 = vertices follow, 70 = closed polyline
        dxf += [(0, 'POLYLINE'), (8, '0'), (66, 1), (10, 0.0), (20, 0.0),
                (30, 0.0), (70, 1)]
        for x, y in loop:
            dxf += [(0, 'VERTEX'), (8, '0'), (10, '%.6f' % x),
                    (20, '%.6f' % y), (30, 0.0)]
        dxf += [(0, 'SEQEND'), (8, '0')]
    dxf += [(0, 'ENDSEC'), (0, 'EOF')]
    with open(fname, 'w') as f:
        f.writelines('%s\n%s\n' % pair for pair in dxf)

def _surface_3d(x):
    """
    Return the points, an array of (x, y, z), and the triangles, an array of
    three point numbers, of the closed surface around the regions with a density
    of 0.5 and higher. The triangles face outwards.

    This is the marching cubes method. The corners of each cube are the centres
    of eight neighbouring elements, and a point of the surface lies on each edge
    of the cube that has a solid and a void corner.

    """
    x = asarray(x, dtype=float)
    # Repeat the elements at the edge, but at the domain's edge instead of half
    # an element outside it. The surface is closed by a layer of void around
    # that, in the same position, so that the domain's faces stay flat:
    coords = [hstack([0, 0, arange(n) + 0.5, n, n]) for n in x.shape]
    x = pad(x, 1, mode='edge') - 0.5
    # Keep the surface slightly away from the corners of the cubes, otherwise
    # points may coincide and parts of the surface touch each other:
    x = where(abs(x) < 0.001, where(x < 0, -0.001, 0.001), x)
    x = pad(x, 1, constant_values=-0.5)

    # The case number of each cube, which has a bit for each solid corner:
    nz, ny, nx = x.shape
    solid = (x > 0).astype(int)
    cases = sum(solid[k:nz - 1 + k, j:ny - 1 + j, i:nx - 1 + i] << (4 * k + 2 * j + i)
                for k in (0, 1) for j in (0, 1) for i in (0, 1))
    # The number in 'x' of a cube's first corner, and from there to the others:
    first = arange(x.size).reshape(x.shape)[:-1, :-1, :-1]
    corners = asarray([0, 1, nx, nx + 1]) #  rearmost face
    corners = hstack([corners, corners + nx * ny])

    # The cube edges (two corners) on which the points of each triangle lie:
    table = _marching_cubes_table()
    edges = [zeros((0, 3, 2), dtype=int)]
    for case in unique(cases):
        if table[case]:
            cubes = first[cases == case]
            edges.append((cubes[:, None, None, None] + corners[asarray(table[case])])
                         .reshape(-1, 3, 2))
    edges = sort(concatenate(edges), axis=2)
    numbers, triangles = unique(edges[..., 0] * x.size + edges[..., 1], return_inverse=True)
    a, b = divmod(numbers, x.size)

    # Interpolate between the two corners, positive Y is up:
    fraction = x.flat[a] / (x.flat[a] - x.flat[b])
    points = []
    for coord, i, j in zip(coords, unravel_index(a, x.shape), unravel_index(b, x.shape)):
        points.append(coord[i] + fraction * (coord[j] - coord[i]))
    points = column_stack([points[2], -points[1] + 0.0, points[0]])

    # Merge the points that coincide at the domain's edge, and remove the
    # triangles that have no area because of that:
    points, numbers = unique(points, axis=0, return_inverse=True)
    triangles = numbers.reshape(-1)[triangles.reshape(-1, 3)]
    a, b, c = triangles.T
    return points, triangles[(a != b) & (b != c) & (c != a)]

def _smooth(points, triangles, corner, passes):
    """
    Return the points of a surface after smoothing it. The domain is between
    (0, 0, 0) and the given corner, points on its faces stay on them.

    This is Taubin's method. Each pass moves the points towards the average of
    their neighbours, and then slightly further back, which limits shrinking.

    """
    # Each triangle edge is used once in each direction, thus this gives all the
    # neighbours of each point:
    start = triangles.T.reshape(-1)
    end = roll(triangles, -1, axis=1).T.reshape(-1)
    count = bincount(start, minlength=len(points))
    free = (points != 0) & (points != corner)
    for factor in (0.5, -0.53) * passes:
        average = column_stack([bincount(start, xyz[end]) / count for xyz in points.T])
        points = points + factor * (average - points) * free
    return points

@lru_cache(maxsize=None)
def _marching_cubes_table():
    """
    Return a list with the triangles for each of the 256 cases of the marching
    cubes method. A triangle is three cube edges, an edge is two corners.

    The corners are numbered along X, then Y (downwards), then Z, and bit 'n' of
    the case number is set if corner 'n' is solid.

    """
    # The corners of each face, counterclockwise if seen from outside the cube:
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    def on_face(edge1, edge2):
        return any(set(edge1 + edge2) <= set(face) for face in faces)

    table = []
    for case in range(256):
        # Lines on the faces, from edge to edge, in the direction that makes the
        # triangles face outwards. If only two opposite corners of a face are
        # solid, they are joined:
        lines = {}
        for face in faces:
            solid = [case >> corner & 1 for corner in face]
            for i in range(4):
                if solid[i - 1] and not solid[i]: #  first void corner
                    j = i
                    while not solid[(j + 1) % 4]:
                        j += 1
                    start = tuple(sorted((face[i - 1], face[i])))
                    end = tuple(sorted((face[j % 4], face[(j + 1) % 4])))
                    lines[end] = start
        # Follow the lines around the cube and divide each loop into triangles:
        triangles = []
        while lines:
            loop = list(lines.popitem())
            while loop[-1] != loop[0]:
                loop.append(lines.pop(loop[-1]))
            loop.pop()
            # A triangle edge may not lie on a face, unless it is a line, since
            # the cube on the other side may then have the same triangle edge:
            for n in range(len(loop)):
                fan = loop[n:] + loop[:n]
                if not any(on_face(fan[0], edge) for edge in fan[2:-1]):
                    break
            triangles += [(fan[0], fan[i], fan[i + 1]) for i in range(1, len(fan) - 1)]
        table.append(triangles)
    return table

def _write_stl(points, triangles, fname):
    """
    Write triangles to a binary STL file.

    """
    corners = points[triangles]
    normals = cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    data = zeros(len(triangles), dtype=[('normal', '<f4', 3), ('corners', '<f4', (3, 3)),
                                        ('attribute', '<u2')])
    data['normal'] = normals / sqrt((normals**2).sum(axis=1))[:, None]
    data['corners'] = corners
    with open(fname, 'wb') as f:
        f.write(b'ToPy'.ljust(80))
        f.write(asarray(len(data), dtype='<u4').tobytes())
        f.write(data.tobytes())

def _write_3mf(points, triangles, fname):
    """
    Write triangles to a 3MF file, in millimetres.

    """
    header = '<?xml version="1.0" encoding="UTF-8"?>\n'
    opc = 'http://schemas.openxmlformats.org/package/2006/'
    types = ('<Types xmlns="' + opc + 'content-types">\n'
             '<Default Extension="rels" ContentType="application/'
             'vnd.openxmlformats-package.relationships+xml"/>\n'
             '<Default Extension="model" ContentType="application/'
             'vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
    rels = ('<Relationships xmlns="' + opc + 'relationships">\n'
            '<Relationship Id="rel0" Target="/3D/3dmodel.model" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            '</Relationships>\n')
    vertex = '<vertex x="%.9g" y="%.9g" z="%.9g"/>\n'
    triangle = '<triangle v1="%d" v2="%d" v3="%d"/>\n'
    model = ('<model unit="millimeter" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             '<resources>\n<object id="1" type="model">\n<mesh>\n<vertices>\n'
             + ''.join(vertex % tuple(row) for row in points.tolist())
             + '</vertices>\n<triangles>\n'
             + ''.join(triangle % tuple(row) for row in triangles.tolist())
             + '</triangles>\n</mesh>\n</object>\n</resources>\n'
             '<build>\n<item objectid="1"/>\n</build>\n</model>\n')
    # A 3MF file is a zip file with these three XML files:
    with ZipFile(fname, 'w', ZIP_DEFLATED) as f:
        f.writestr('[Content_Types].xml', header + types)
        f.writestr('_rels/.rels', header + rels)
        f.writestr('3D/3dmodel.model', header + model)

def _write_msh(x, fname, scale):
    """
    Write all the elements and their densities to a Gmsh MSH file (version 2.2).

    """
    dim = x.ndim
    if dim == 2:
        x = x[None]  # one layer of elements
    nelz, nely, nelx = x.shape
    # Nodes and elements are numbered along Y (downwards), then X, then Z:
    k, i, j = indices((nelz + 1 if dim == 3 else 1, nelx + 1, nely + 1)).reshape(3, -1)
    nodes = column_stack([arange(1, k.size + 1), i * scale, -j * scale + 0.0, k * scale])
    k, i, j = indices((nelz, nelx, nely)).reshape(3, -1)
    layer = (nelx + 1) * (nely + 1) #  number of nodes in the X-Y plane
    first = k * layer + i * (nely + 1) + j + 1 #  upper left node
    corners = [first, first + 1, first + nely + 2, first + nely + 1]
    if dim == 3:
        corners += [corner + layer for corner in corners]
    density = x[k, j, i]
    nums = arange(1, density.size + 1)
    group = where(density >= 0.5, 1, 2)
    # Element type (3 = quadrangle, 5 = hexahedron), number of tags, and the
    # tags, which are the physical group and the geometrical entity:
    etype = full(nums.size, 3 if dim == 2 else 5)
    elems = column_stack([nums, etype, full(nums.size, 2), group, group] + corners)
    with open(fname, 'w') as f:
        f.write('$MeshFormat\n2.2 0 8\n$EndMeshFormat\n')
        f.write('$PhysicalNames\n2\n%d 1 "solid"\n%d 2 "void"\n$EndPhysicalNames\n'
                % (dim, dim))
        f.write('$Nodes\n%d\n' % len(nodes))
        savetxt(f, nodes, fmt='%d %.10g %.10g %.10g')
        f.write('$EndNodes\n$Elements\n%d\n' % len(elems))
        savetxt(f, elems, fmt='%d')
        # One string (name), one real (time) and three integers (time step,
        # values per element and number of elements):
        f.write('$EndElements\n$ElementData\n1\n"Density"\n1\n0.0\n3\n0\n1\n%d\n'
                % len(elems))
        savetxt(f, column_stack([nums, density]), fmt='%d %.6g')
        f.write('$EndElementData\n')

def _timestamp():
    """
    Create and return a timestamp string.

    """
    now = datetime.now()
    day = _fixstring(str(now.day))
    month = _fixstring(str(now.month))
    year = str(now.year)
    hour = _fixstring(str(now.hour))
    minute = _fixstring(str(now.minute))
    ts = day + '-' + month + '-' + year + '-' + hour + 'h' + minute
    return ts

def _fixstring(s):
    """
    Fix the string by adding a zero in front if single digit number.

    """
    if len(s) == 1:
        s = '0' + s
    return s

def _fixiternum(s):
    """
    Fix the string by adding a zero in front if double digit number, and two
    zeros if single digit number.

    """
    if len(s) == 2:
        s = '0' + s
    elif len(s) == 1:
        s = '00' + s
    return s

# EOF visualisation.py
