# Thin wrapper around tasks.py so the same targets work with GNU make, mingw32-make,
# or plain `python tasks.py <target>` on machines without make.
PY ?= python

.PHONY: setup data train eval figures test build demo smoke docs check package cleanroom all classify

setup:     ; $(PY) tasks.py setup
data:      ; $(PY) tasks.py data
train:     ; $(PY) tasks.py train
eval:      ; $(PY) tasks.py eval
figures:   ; $(PY) tasks.py figures
test:      ; $(PY) tasks.py test
build:     ; $(PY) tasks.py build
demo:      ; $(PY) tasks.py demo
smoke:     ; $(PY) tasks.py smoke
docs:      ; $(PY) tasks.py docs
check:     ; $(PY) tasks.py check
package:   ; $(PY) tasks.py package
cleanroom: ; $(PY) tasks.py cleanroom
classify:  ; $(PY) tasks.py classify $(FILE)
all:       ; $(PY) tasks.py all
