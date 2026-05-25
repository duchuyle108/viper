class WatcherError(Exception):
    pass


class AlreadyCollectingError(WatcherError):
    pass


class NotCollectingError(WatcherError):
    pass


class InvalidTopologyError(WatcherError):
    pass