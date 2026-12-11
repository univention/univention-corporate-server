# SPDX-FileCopyrightText: 2020-2026 Florian Best
# SPDX-License-Identifier: MIT

from __future__ import annotations

from collections.abc import Callable
from ctypes import (
    CDLL, CFUNCTYPE, POINTER, Structure, _Pointer, byref, c_char, c_char_p, c_int, c_size_t, c_void_p, cast, memmove,
    sizeof,
)
from ctypes.util import find_library
from enum import IntEnum
from typing import Literal, cast as typing_cast, overload


__all__ = (
    'PAM_ABORT',
    'PAM_ACCT_EXPIRED',
    'PAM_AUTHINFO_UNAVAIL',
    'PAM_AUTHTOK_DISABLE_AGING',
    'PAM_AUTHTOK_ERR',
    'PAM_AUTHTOK_EXPIRED',
    'PAM_AUTHTOK_LOCK_BUSY',
    'PAM_AUTHTOK_RECOVER_ERR',
    'PAM_AUTH_ERR',
    'PAM_BAD_ITEM',
    'PAM_BUF_ERR',
    'PAM_CHANGE_EXPIRED_AUTHTOK',
    'PAM_CONV',
    'PAM_CONV_ERR',
    'PAM_CRED_ERR',
    'PAM_CRED_EXPIRED',
    'PAM_CRED_INSUFFICIENT',
    'PAM_CRED_UNAVAIL',
    'PAM_DATA_SILENT',
    'PAM_DELETE_CRED',
    'PAM_DISALLOW_NULL_AUTHTOK',
    'PAM_ERROR_MSG',
    'PAM_ESTABLISH_CRED',
    'PAM_IGNORE',
    'PAM_MAXTRIES',
    'PAM_MODULE_UNKNOWN',
    'PAM_NEW_AUTHTOK_REQD',
    'PAM_NO_MODULE_DATA',
    'PAM_OPEN_ERR',
    'PAM_PERM_DENIED',
    'PAM_PROMPT_ECHO_OFF',
    'PAM_PROMPT_ECHO_ON',
    'PAM_REFRESH_CRED',
    'PAM_REINITIALIZE_CRED',
    'PAM_RHOST',
    'PAM_RUSER',
    'PAM_SERVICE',
    'PAM_SERVICE_ERR',
    'PAM_SESSION_ERR',
    'PAM_SILENT',
    'PAM_SUCCESS',
    'PAM_SYMBOL_ERR',
    'PAM_SYSTEM_ERR',
    'PAM_TEXT_INFO',
    'PAM_TRY_AGAIN',
    'PAM_TTY',
    'PAM_USER',
    'PAM_USER_PROMPT',
    'PAM_USER_UNKNOWN',
    'PAM_XDISPLAY',
    'error',
    'pam',
)


class PamHandle(Structure):
    """wrapper class for pam_handle_t pointer"""

    _fields_ = [('handle', c_void_p)]

    def __init__(self) -> None:
        Structure.__init__(self)
        self.handle = 0


class PamMessage(Structure):
    """wrapper class for pam_message structure"""

    _fields_ = [('msg_style', c_int), ('msg', c_char_p)]

    def __repr__(self) -> str:
        return "<PamMessage %i '%s'>" % (self.msg_style, self.msg)


class PamResponse(Structure):
    """wrapper class for pam_response structure"""

    _fields_ = [('resp', c_char_p), ('resp_retcode', c_int)]

    def __repr__(self) -> str:
        return "<PamResponse %i '%s'>" % (self.resp_retcode, self.resp)


conv_func = CFUNCTYPE(c_int, c_int, POINTER(POINTER(PamMessage)), POINTER(POINTER(PamResponse)), c_void_p)
_Conversation = Callable[['pam', list[tuple[bytes | None, int]], object], list[tuple[bytes, int]]]


class PamConv(Structure):
    """wrapper class for pam_conv structure"""

    _fields_ = [('conv', conv_func), ('appdata_ptr', c_void_p)]


libc = CDLL(find_library('c'))
libpam = CDLL(find_library('pam'))
libpam_misc = CDLL(find_library('pam_misc'))

calloc = libc.calloc
calloc.restype = c_void_p
calloc.argtypes = [c_size_t, c_size_t]

# bug #6 (@NIPE-SYSTEMS), some libpam versions don't include this function
if hasattr(libpam, 'pam_end'):
    pam_end = libpam.pam_end
    pam_end.restype = c_int
    pam_end.argtypes = [PamHandle, c_int]
else:
    pam_end = None

pam_start = libpam.pam_start
pam_start.restype = c_int
pam_start.argtypes = [c_char_p, c_char_p, POINTER(PamConv), POINTER(PamHandle)]

pam_setcred = libpam.pam_setcred
pam_setcred.restype = c_int
pam_setcred.argtypes = [PamHandle, c_int]

pam_strerror = libpam.pam_strerror
pam_strerror.restype = c_char_p
pam_strerror.argtypes = [PamHandle, c_int]

pam_authenticate = libpam.pam_authenticate
pam_authenticate.restype = c_int
pam_authenticate.argtypes = [PamHandle, c_int]

pam_acct_mgmt = libpam.pam_acct_mgmt
pam_acct_mgmt.restype = c_int
pam_acct_mgmt.argtypes = [PamHandle, c_int]

pam_chauthtok = libpam.pam_chauthtok
pam_chauthtok.restype = c_int
pam_chauthtok.argtypes = [PamHandle, c_int]

pam_open_session = libpam.pam_open_session
pam_open_session.restype = c_int
pam_open_session.argtypes = [PamHandle, c_int]

pam_close_session = libpam.pam_close_session
pam_close_session.restype = c_int
pam_close_session.argtypes = [PamHandle, c_int]

pam_set_item = libpam.pam_set_item
pam_set_item.restype = c_int
pam_set_item.argtypes = [PamHandle, c_int, c_void_p]

pam_get_item = libpam.pam_get_item
pam_get_item.restype = c_int
pam_get_item.argtypes = [PamHandle, c_int, POINTER(c_void_p)]

pam_putenv = libpam.pam_putenv
pam_putenv.restype = c_int
pam_putenv.argtypes = [PamHandle, c_char_p]

pam_getenv = libpam.pam_getenv
pam_getenv.restype = c_char_p
pam_getenv.argtypes = [PamHandle, c_char_p]

pam_getenvlist = libpam.pam_getenvlist
pam_getenvlist.restype = POINTER(c_char_p)
pam_getenvlist.argtypes = [PamHandle]

if find_library('pam_misc'):
    libpam_misc = CDLL(find_library('pam_misc'))
else:
    libpam_misc = None

if libpam_misc is not None and getattr(libpam_misc, '_name', None):
    pam_misc_setenv = libpam_misc.pam_misc_setenv
    pam_misc_setenv.restype = c_int
    pam_misc_setenv.argtypes = [PamHandle, c_char_p, c_char_p, c_int]
else:
    pam_misc_setenv = None

PAM_ABORT = 26
PAM_ACCT_EXPIRED = 13
PAM_AUTHINFO_UNAVAIL = 9
PAM_AUTHTOK_DISABLE_AGING = 23
PAM_AUTHTOK_ERR = 20
PAM_AUTHTOK_EXPIRED = 27
PAM_AUTHTOK_LOCK_BUSY = 22
PAM_AUTHTOK_RECOVER_ERR = 21
PAM_AUTH_ERR = 7
PAM_BAD_ITEM = 29
PAM_BUF_ERR = 5
PAM_CHANGE_EXPIRED_AUTHTOK = 32
PAM_CONV = 5
PAM_CONV_ERR = 19
PAM_CRED_ERR = 17
PAM_CRED_EXPIRED = 16
PAM_CRED_INSUFFICIENT = 8
PAM_CRED_UNAVAIL = 15
PAM_DATA_SILENT = 1073741824
PAM_DELETE_CRED = 4
PAM_DISALLOW_NULL_AUTHTOK = 1
PAM_ERROR_MSG = 3
PAM_ESTABLISH_CRED = 2
PAM_IGNORE = 25
PAM_MAXTRIES = 11
PAM_MODULE_UNKNOWN = 28
PAM_NEW_AUTHTOK_REQD = 12
PAM_NO_MODULE_DATA = 18
PAM_OPEN_ERR = 1
PAM_PERM_DENIED = 6
PAM_PROMPT_ECHO_OFF = 1
PAM_PROMPT_ECHO_ON = 2
PAM_REFRESH_CRED = 16
PAM_REINITIALIZE_CRED = 8
PAM_RHOST = 4
PAM_RUSER = 8
PAM_SERVICE = 1
PAM_SERVICE_ERR = 3
PAM_SESSION_ERR = 14
PAM_SILENT = 32768
PAM_SUCCESS = 0
PAM_SYMBOL_ERR = 2
PAM_SYSTEM_ERR = 4
PAM_TEXT_INFO = 4
PAM_TRY_AGAIN = 24
PAM_TTY = 3
PAM_USER = 2
PAM_USER_PROMPT = 9
PAM_USER_UNKNOWN = 10
PAM_XDISPLAY = 11


class _PamItem(IntEnum):
    SERVICE = PAM_SERVICE
    USER = PAM_USER
    TTY = PAM_TTY
    CONV = PAM_CONV
    XDISPLAY = PAM_XDISPLAY


PAM_SERVICE = _PamItem.SERVICE
PAM_USER = _PamItem.USER
PAM_TTY = _PamItem.TTY
PAM_CONV = _PamItem.CONV
PAM_XDISPLAY = _PamItem.XDISPLAY

if libpam_misc is not None and getattr(libpam_misc, '_name', None):
    pam_misc_setenv = libpam_misc.pam_misc_setenv
    pam_misc_setenv.restype = c_int
    pam_misc_setenv.argtypes = [PamHandle, c_char_p, c_char_p, c_int]
else:
    pam_misc_setenv = None


class error(Exception):  # noqa: N801
    def __init__(self, pam: pam, errno: int, reason: bytes | str | None = None) -> None:
        self.errno = errno
        if reason is None:
            reason = pam_strerror(pam.pamh, errno)
        super().__init__(reason, errno)


class pam:  # noqa: N801
    __slots__ = ('callback', 'conv', 'pamh', 'service', 'user', 'user_data')

    def __init__(self) -> None:
        self.pamh = PamHandle()
        self.conv = None
        self.callback = None
        self.service = None
        self.user = None
        self.user_data = None
        self.__set_conversation(None)

    def start(self, service: str | bytes | None = None, user: str | bytes | None = None, callback: _Conversation | None = None) -> None:
        if service is not None:
            self.service = self.__securestring(service)
        if user is not None:
            self.user = self.__securestring(user)
        if callback is not None:
            self.__set_conversation(callback)

        assert self.callback is not None
        assert self.pamh is not None
        retval = pam_start(self.service, self.user, byref(self.callback), byref(self.pamh))
        if retval != PAM_SUCCESS:
            raise error(self, retval, b'pam_start() failed')

    def __set_conversation(self, conv: _Conversation | None) -> None:
        self.conv = conv

        @conv_func
        def callback(
            n_messages: int,
            messages: _Pointer[_Pointer[PamMessage]],
            p_response: _Pointer[_Pointer[PamResponse]],
            app_data: c_void_p,
        ) -> int:
            message_array = [messages[i] for i in range(n_messages)]
            # Create an array of n_messages response objects
            addr = calloc(n_messages, sizeof(PamResponse))
            response = cast(addr, POINTER(PamResponse))
            p_response[0] = response

            if conv is None:
                return PAM_CONV_ERR

            query_list = [(x.contents.msg, x.contents.msg_style) for x in message_array]
            try:
                result_list = conv(self, query_list, self.user_data)
            except BaseException as exc:
                import traceback

                print('EXC', exc, traceback.format_exc())  # TODO: drop me? logging?
                return PAM_CONV_ERR

            if not isinstance(result_list, list):
                return PAM_CONV_ERR

            if len(result_list) != n_messages:
                return PAM_CONV_ERR

            for index, result in enumerate(result_list):
                resp = response[index]
                if not isinstance(result, tuple) or len(result) != 2:
                    return PAM_CONV_ERR

                answer, retcode = result
                if not isinstance(answer, bytes) or b'\x00' in answer or not isinstance(retcode, int):
                    return PAM_CONV_ERR

                # if message.contents.msg_style == PAM_PROMPT_ECHO_OFF or 0:
                dst = calloc(len(answer) + 1, sizeof(c_char))
                memmove(dst, c_char_p(answer), len(answer))
                resp.resp = dst
                resp.resp_retcode = retcode

            return PAM_SUCCESS

        self.callback = PamConv(callback, 0)

    def authenticate(self, flags: int = 0) -> None:
        retval = pam_authenticate(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def setcred(self, flags: int = 0) -> None:  # flags=PAM_REINITIALIZE_CRED ?
        retval = pam_setcred(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def acct_mgmt(self, flags: int = 0) -> None:
        retval = pam_acct_mgmt(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def chauthtok(self, flags: int = 0) -> None:
        retval = pam_chauthtok(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def open_session(self, flags: int = 0) -> None:
        retval = pam_open_session(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def close_session(self, flags: int = 0) -> None:
        retval = pam_close_session(self.pamh, int(flags))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    @overload
    def set_item(self, item_type: Literal[_PamItem.CONV], item: _Conversation) -> None:
        ...

    @overload
    def set_item(self, item_type: _PamItem, item: str | bytes) -> None:
        ...

    def set_item(self, item_type: int, item: _Conversation | str | bytes) -> None:
        if item_type == PAM_CONV:
            if not callable(item):
                raise TypeError('parameter must be a function')

            self.__set_conversation(typing_cast(_Conversation, item))
            assert self.callback is not None
            native_item = cast(byref(self.callback), c_void_p)
        else:
            if not isinstance(item, (str, bytes)):
                raise TypeError('parameter must be a string')

            if item_type == PAM_USER:
                self.user = self.__securestring(item)
            elif item_type == PAM_SERVICE:
                self.service = self.__securestring(item)
            elif item_type not in (PAM_TTY, PAM_XDISPLAY):
                raise TypeError('bad parameter')

            native_item = cast(c_char_p(self.__securestring(item)), c_void_p)

        assert self.pamh is not None
        retval = pam_set_item(self.pamh, int(item_type), native_item)

        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def get_item(self, item_type: int) -> bytes | Callable[..., int] | None:
        item = byref(c_void_p())
        retval = pam_get_item(self.pamh, int(item_type), item)
        if retval != PAM_SUCCESS:
            raise error(self, retval)
        if item_type == PAM_CONV:
            return typing_cast(Callable[..., int], cast(item, POINTER(PamConv)).contents.conv)
        return cast(item, POINTER(c_char_p)).contents.value

    def putenv(self, value: bytes) -> None:
        if not isinstance(value, bytes) or b'\x00' in value:
            raise TypeError('parameter must be a string')

        retval = pam_putenv(self.pamh, value)
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def getenv(self, env: bytes) -> bytes | None:
        return pam_getenv(self.pamh, env)

    def getenvlist(self) -> list[bytes]:
        env: list[bytes] = []
        for x in pam_getenvlist(self.pamh):
            if x is None:
                break
            env.append(x)
        return env

    def setUserData(self, data: object) -> None:  # noqa: N802
        self.user_data = data

    def misc_setenv(self, name: str | bytes, value: str | bytes, readonly: bool | int) -> None:
        if pam_misc_setenv is None:
            raise error(self, PAM_SYSTEM_ERR)

        retval = pam_misc_setenv(self.pamh, self.__securestring(name), self.__securestring(value), int(readonly))
        if retval != PAM_SUCCESS:
            raise error(self, retval)

    def __securestring(self, string: str | bytes) -> bytes:
        if isinstance(string, str):
            string = string.encode('UTF-8')
        if not isinstance(string, bytes):
            raise TypeError('parameter must be a string')
        if b'\x00' in string:
            raise error(self, PAM_SYSTEM_ERR)

        return string

    def end(self) -> None:
        if pam_end is not None:
            pam_end(self.pamh, PAM_SUCCESS)
            self.pamh = None

    def __del__(self) -> None:
        if self.pamh:
            self.end()

    def __repr__(self) -> str:
        return '<pam object, service="%s", user="%s", conv=0x%x, pamh=0x%x>' % (self.service, self.user, id(self.callback), id(self.pamh))
