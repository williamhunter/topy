"""
# =============================================================================
# Parse a ToPy problem definition (TPD) file to a Python dictionary.
# =============================================================================
"""

import re
from difflib import get_close_matches

import numpy as np
from scipy import sparse

from .utils import get_logger
from . import elements

logger = get_logger(__name__)

# All the keywords, see 'docs/template.tpd' for an explanation of each:
KEYWORDS = """
    PROB_TYPE PROB_NAME DOF_PN ELEM_K NUM_ELEM_X NUM_ELEM_Y NUM_ELEM_Z
    VOL_FRAC FILT_RAD ETA APPROX NUM_ITER CHG_STOP
    P_FAC P_MAX P_HOLD P_INCR P_CON
    Q_FAC Q_MAX Q_HOLD Q_INCR Q_CON
    FXTR_NODE_X FXTR_NODE_Y FXTR_NODE_Z
    LOAD_NODE_X LOAD_NODE_Y LOAD_NODE_Z
    LOAD_VALU_X LOAD_VALU_Y LOAD_VALU_Z
    LOAD_NODE_X_OUT LOAD_NODE_Y_OUT LOAD_NODE_Z_OUT
    LOAD_VALU_X_OUT LOAD_VALU_Y_OUT LOAD_VALU_Z_OUT
    PASV_ELEM ACTV_ELEM
""".split()


# ========================
# === Public functions ===
# ========================
def tpd_file2dict(fname):
    """
    Read in *all* the parameters from a TPD file and return a dictionary.

    The file type must be a valid ToPy problem definition file, see the
    <examples/scripts> folder for an explanation of how the input must look
    (refer to 'docs/template.tpd'). This function checks for the file version, and
    decides which parser to call.

    INPUTS:
        fname -- file name of tpd file.

    OUTPUTS:
        A dictionary.

    ADDITIONAL INPUTS (arguments and/or keyword arguments):
        None.

    EXAMPLES:
        >>> tpd_file2dict('2d_beam.tpd')

    """
    with open(fname, 'r') as f:
        s = f.read()
    # Check for file version header, and parse:
    if s.startswith('[ToPy Problem Definition File v2007]') != True:
        raise Exception('Input file or format not recognised')
    elif s.startswith('[ToPy Problem Definition File v2007]') == True:
        d = _parsev2007file(s)
        logger.info('ToPy problem definition (TPD) file successfully parsed.')
        logger.info('TPD file name: {} (v2007)\n'.format(fname))
    # Very basic parameter checking, exit on error:
    _checkparams(d)
    # Future file versions, enter <if> and <elif> as per above and define new
    # _parsev20??file()
    # See method below...
    return d


def config2dict(config):
    """
    Read in *all* the parameters from config and return a dictionary.


    INPUTS:
        config -- config dictionary with minimal set of params.

    OUTPUTS:
        A dictionary.

    ADDITIONAL INPUTS (arguments and/or keyword arguments):
        None.

    EXAMPLES:
        >>> config2dict({'some_key': some_value})

    """

    d = _parse_dict(config)
    # Very basic parameter checking, exit on error:
    _checkparams(d)
    # See method below...
    return d


# =====================================
# === Private functions and helpers ===
# =====================================
def _parsev2007file(s):
    """
    Parse a version 2007 ToPy problem definition file to a dictionary.

    """
    snew = s.splitlines()[1:]
    snew = [line.split('#')[0] for line in snew] # Get rid of all comments
    # Whitespace is removed below, thus '31 65' would become '3165':
    for line in snew:
        keyword, _, value = line.partition(':')
        if keyword.strip() != 'PROB_NAME' and re.search(r'[\d.]\s+[\d.]', value):
            raise ValueError("Space between numbers in '%s', use semicolons to "
                             "separate values." % line.strip())
    snew = [line.replace('\t', '') for line in snew]
    snew = [line.replace(' ', '') for line in snew]
    snew = list(filter(len, snew))

    lines = [line.split(':') for line in snew]
    _checkduplicates([line[0] for line in lines])
    return _parse_dict(dict(lines))


def _checkduplicates(keywords):
    """
    Raise an error if a keyword is used more than once, since it is not clear
    which of the values must be used.

    """
    for keyword in keywords:
        if keywords.count(keyword) > 1:
            raise ValueError("'%s' is specified more than once." % keyword)

def _checkkeywords(d):
    """
    Raise an error if there is an unknown keyword, it is probably misspelt.

    """
    for keyword in d:
        if keyword not in KEYWORDS:
            msg = "'%s' is not a ToPy keyword." % keyword
            match = get_close_matches(str(keyword).upper(), KEYWORDS, n=1)
            if match:
                msg += " Did you mean '%s'?" % match[0]
            raise ValueError(msg)

def _checkcontinuation(d):
    """
    Raise an error if only some of the keywords that increase a penalty factor
    are specified, they only work together.

    """
    for factor in 'PQ':
        group = [factor + end for end in ('_MAX', '_HOLD', '_INCR', '_CON')]
        missing = [keyword for keyword in group if keyword not in d]
        if 0 < len(missing) < len(group):
            raise ValueError("%s, %s, %s and %s must be used together, but %s "
                             "is missing." % (*group, ' and '.join(missing)))

def _parse_dict(d):
    _checkkeywords(d)
    _checkcontinuation(d)
       # Read/convert minimum required input and convert, else exit:
    d = d.copy()
    try:
        d['PROB_TYPE'] = d['PROB_TYPE'].lower()
        d['VOL_FRAC'] = float(d['VOL_FRAC'])
        d['FILT_RAD'] = float(d['FILT_RAD'])
        d['P_FAC'] = float(d['P_FAC'])
        d['NUM_ELEM_X'] = int(d['NUM_ELEM_X'])
        d['NUM_ELEM_Y'] = int(d['NUM_ELEM_Y'])
        d['NUM_ELEM_Z'] = int(d['NUM_ELEM_Z'])
        d['DOF_PN'] = int(d['DOF_PN'])
        d['ETA'] = str(d['ETA']).lower()
        d['ELEM_TYPE'] = d['ELEM_K']
    except:
        raise ValueError('One or more parameters incorrectly specified.')

    # Look up the element stiffness matrix:
    if d['ELEM_TYPE'] not in elements.__all__:
        raise ValueError("'%s' is not a ToPy element (ELEM_K), use one of: %s."
                         % (d['ELEM_TYPE'], ', '.join(elements.__all__)))
    d['ELEM_K'] = getattr(elements, d['ELEM_TYPE'])

    # Check for number of iterations or change stop value:
    try:
        d['NUM_ITER'] = int(d['NUM_ITER'])
    except KeyError:
        try:
            d['CHG_STOP'] = float(d['CHG_STOP'])
        except KeyError:
            raise ValueError("Neither NUM_ITER nor CHG_STOP was declared")

    # Check for GSF penalty factor:
    try:
        d['Q_FAC'] = float(d['Q_FAC'])
    except KeyError:
        pass

    # Check for continuation parameters:
    try:
        d['P_MAX'] = float(d['P_MAX'])
        d['P_HOLD'] = int(d['P_HOLD'])
        d['P_INCR'] = float(d['P_INCR'])
        d['P_CON'] = float(d['P_CON'])
    except KeyError:
        pass

    try:
        d['Q_MAX'] = float(d['Q_MAX'])
        d['Q_HOLD'] = int(d['Q_HOLD'])
        d['Q_INCR'] = float(d['Q_INCR'])
        d['Q_CON'] = float(d['Q_CON'])
    except KeyError:
        pass

    # Check for active elements:
    try:
        d['ACTV_ELEM'] = _tpd2vec(d['ACTV_ELEM'], int) - 1
    except KeyError:
        d['ACTV_ELEM'] = _tpd2vec('', int)
    except AttributeError:
        pass

    # Check for passive elements:
    try:
        d['PASV_ELEM'] = _tpd2vec(d['PASV_ELEM'], int) - 1
    except KeyError:
        d['PASV_ELEM'] = _tpd2vec('', int)
    except AttributeError:
        pass

    # Check if diagonal quadratic approximation is required:
    try:
        d['APPROX'] = d['APPROX'].lower()
    except KeyError:
        pass

    # How to do the following compactly (perhaps loop through keys)? Check for
    # keys and create fixed DOF vector, loaded DOF vector and load values
    # vector.
    dofpn = d['DOF_PN']

    x = d.get('FXTR_NODE_X', '')
    y = d.get('FXTR_NODE_Y', '')
    z = d.get('FXTR_NODE_Z', '')
    d['FIX_DOF'] = _dofvec(x, y, z, dofpn)

    x = d.get('LOAD_NODE_X', '')
    y = d.get('LOAD_NODE_Y', '')
    z = d.get('LOAD_NODE_Z', '')
    d['LOAD_DOF'] = _dofvec(x, y, z, dofpn)

    x = d.get('LOAD_VALU_X', '')
    y = d.get('LOAD_VALU_Y', '')
    z = d.get('LOAD_VALU_Z', '')
    d['LOAD_VAL'] = _valvec(x, y, z)

    x = d.get('LOAD_NODE_X_OUT', '')
    y = d.get('LOAD_NODE_Y_OUT', '')
    z = d.get('LOAD_NODE_Z_OUT', '')
    d['LOAD_DOF_OUT'] = _dofvec(x, y, z, dofpn)

    x = d.get('LOAD_VALU_X_OUT', '')
    y = d.get('LOAD_VALU_Y_OUT', '')
    z = d.get('LOAD_VALU_Z_OUT', '')
    d['LOAD_VAL_OUT'] = _valvec(x, y, z)


    # The following entries are created and added to the dictionary,
    # they are not specified in the ToPy problem definition file:
    Ksize = d['DOF_PN'] * (d['NUM_ELEM_X'] + 1) * (d['NUM_ELEM_Y'] + 1) * \
    (d['NUM_ELEM_Z'] + 1) #  Number of DOF in the structure
    d['K'] = sparse.csc_matrix((Ksize, Ksize)) #  Global stiffness matrix
    d['E2SDOFMAPI'] =  _e2sdofmapinit(d['NUM_ELEM_X'], d['NUM_ELEM_Y'], \
    d['DOF_PN']) #  Initial element to structure DOF mapping

    return d

def _tpd2vec(seq, dtype=float):
    """
    Convert a tpd file string to a vector, return a NumPy array.

    EXAMPLES:
        >>> _tpd2vec('1|13|4; 20; 25|28')
        array([  1.,   5.,   9.,  13.,  20.,  25.,  26.,  27.,  28.])
        >>> _tpd2vec('5.5; 1.2@3; 3|7|2')
        array([ 5.5,  1.2,  1.2,  1.2,  3. ,  5. ,  7. ])
        >>> _tpd2vec(' ')
        array([], dtype=float64)

    """
    finalvec = np.array([], dtype)
    for s in seq.split(';'):
        if not s.strip():
            continue  # nothing here, e.g., after a trailing semicolon
        try:
            if s.count('|'):
                values = [dtype(v) for v in s.split('|')]
                values[1] += 1
                vec = np.arange(*values)
            elif s.count('@'):
                value, num = s.split('@')
                vec = np.ones(int(num)) * dtype(value)
            else:
                vec = [dtype(s)]
        except ValueError:
            raise ValueError("'%s' in '%s' is incorrectly specified, use "
                             "semicolons to separate values." % (s, seq))
        finalvec = np.append(finalvec, vec)
    return finalvec

def _dofvec(x, y, z, dofpn):
    """
    DOF vector.

    """
    try:
        vec_x = _tpd2vec(x)
    except AttributeError:
        vec_x = np.array(x)

    try:
        vec_y = _tpd2vec(y)
    except AttributeError:
        vec_y = np.array(y)

    try:
        vec_z = _tpd2vec(z)
    except AttributeError:
        vec_z = np.array(z)

    dofx = (vec_x - 1) * dofpn
    dofy = (vec_y - 1) * dofpn + 1
    if dofpn == 2:
        dofz = []
    else:
        dofz = (vec_z - 1) * dofpn + 2
    return np.r_[dofx, dofy, dofz].astype(int)

def _valvec(x, y, z):
    """
    Values (e.g., of loads) vector.

    """
    try:
        vec_x = _tpd2vec(x)
    except AttributeError:
        vec_x = x

    try:
        vec_y = _tpd2vec(y)
    except AttributeError:
        vec_y = y

    if z:
        try:
            vec_z = _tpd2vec(z)
        except AttributeError:
            vec_z = z
    else:
        vec_z = []

    return np.r_[vec_x, vec_y, vec_z]

def _e2sdofmapinit(nelx, nely, dofpn):
    """
    Create the initial element to structure (e2s) DOF mapping (connectivity).
    Return a vector as a NumPy array.

    """
    if dofpn == 1:
        e2s = np.r_[1, (nely + 2), (nely + 1), 0]
        e2s = np.r_[e2s, (e2s + (nelx + 1) * (nely + 1))]
    elif dofpn == 2:
        b = np.arange(2 * (nely + 1), 2 * (nely + 1) + 2)
        a = b + 2
        e2s = np.r_[2, 3, a, b, 0, 1]
    elif dofpn == 3:
        d = np.arange(3)
        a = d + 3
        c = np.arange(3 * (nely + 1), 3 * (nely + 1) + 3)
        b = np.arange(3 * (nely + 2), 3 * (nely + 2) + 3)
        h = np.arange(3 * (nelx + 1) * (nely + 1), 3 * (nelx + 1) * (nely + 1) + 3)
        e = np.arange(3 * ((nelx+1) * (nely+1)+1), 3 * ((nelx+1) * (nely+1)+1) + 3)
        g = np.arange(3 * ((nelx + 1) * (nely + 1) + (nely + 1)),\
            3 * ((nelx + 1) * (nely + 1) + (nely + 1)) + 3)
        f = np.arange(3 * ((nelx + 1) * (nely + 1) + (nely + 2)),\
            3 * ((nelx + 1) * (nely + 1) + (nely + 2)) + 3)
        e2s = np.r_[a, b, c, d, e, f, g, h]
    return e2s


def _checkparams(d):
    """
    Does a few *very basic* checks with regards to the ToPy input parameters.
    A message will be printed to screen *guessing* a possible problem in
    the input data, if found.

    """
    if d['LOAD_DOF'].size != d['LOAD_VAL'].size:
        raise ValueError('Load vector and load value vector lengths not equal.')
    if d['LOAD_VAL'].size + d['LOAD_DOF'].size == 0:
        raise ValueError('No load(s) or no loaded node(s) specified.')
    # Check for rigid body motion and warn user:
    if d['DOF_PN'] == 2:
        if 'FXTR_NODE_X' not in d or 'FXTR_NODE_Y' not in d:
            logger.info('\n\tToPy warning: Rigid body motion in 2D is possible!\n')
    if d['DOF_PN'] == 3:
        if 'FXTR_NODE_X' not in d or 'FXTR_NODE_Y' not in d\
        or 'FXTR_NODE_Z' not in d:
            logger.info('\n\tToPy warning: Rigid body motion in 3D is possible!\n')

# EOF parser.py
