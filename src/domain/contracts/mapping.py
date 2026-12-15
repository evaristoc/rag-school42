"""
Defines the types of file extensions recognized by the system.

This module contains the FType enumeration and the FExtension mapping
to define which file extensions correspond to specific content types.
"""
from enum import Enum
from typing import Mapping


class FType(Enum):
    """
    Enumeration representing different types of code or documentation files.

    Types include specific code types (e.g., CODEPY, CODECU, CODESH),
    a general 'allcode' type, 'doc' (documentation), and 'all'.
    """
    CODEPY = 'codepy'
    CODECU = 'codecu'
    CODESH = 'codesh'
    CODEDCK = 'codedck'
    ALLCODE = 'allcode'
    DOC = 'doc'
    ALL = 'all'


FExtension: Mapping[FType, set[str]] = {
    FType.CODEPY: {'.py'},
    FType.DOC: {'.md', '.txt'},
    FType.ALL: {'.py', '.md', '.txt'}
}
