#!/bin/sh
# ctxpack post-commit hook
touch "$(git rev-parse --show-toplevel)/.ctx/.commit_hook"
