#!/bin/bash

export COMFY_CLOUD_API_KEY="$(
    secret-tool lookup service comfy-cloud key api
)"

exec flatpak run org.gimp.GIMP "$@"