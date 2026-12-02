#!/usr/bin/python3
# coding=utf-8

#   Copyright 2026 EPAM Systems
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.

""" Per-task memory: latest report pushed by each indexer """

import threading
import time

# An indexer silent for this long is dropped (it stopped or restarted under a new id).
FORGET_AFTER_SECONDS = 120.0

_reports = {}
_reports_lock = threading.Lock()


def _key(data):
    # Host survives a restart in place, so the new report replaces the old one instead of adding a ghost.
    return data.get("host") or data.get("pylon_id")


def store_report(data, now=None):
    """ Keep the newest task_memory_report per indexer; a goodbye removes it """
    key = _key(data)
    if not key:
        return
    with _reports_lock:
        if data.get("stopping"):
            current = _reports.get(key)
            # Only forget it if the goodbye is from the pylon we hold, not an older instance.
            if current is not None and current[1].get("pylon_id") == data.get("pylon_id"):
                _reports.pop(key, None)
            return
        _reports[key] = (now if now is not None else time.time(), data)


def latest_reports(now=None):
    """ Every live indexer's last report, with its age in seconds """
    now = now if now is not None else time.time()
    result = []
    with _reports_lock:
        for key in list(_reports):
            received, data = _reports[key]
            age = now - received
            if age > FORGET_AFTER_SECONDS:
                _reports.pop(key, None)
                continue
            result.append(dict(data, age_seconds=round(age, 1)))
    return result
