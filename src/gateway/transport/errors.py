from __future__ import annotations


class TransportError(Exception):
    pass


class StartupError(TransportError):
    pass


class SendError(TransportError):
    pass


class ReadError(TransportError):
    pass


class AbortError(TransportError):
    pass


StartupFailed = StartupError
SendFailed = SendError
ReadFailed = ReadError
AbortFailed = AbortError
