#!/bin/bash

# This script must be sourced, not executed
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "Error: This script must be sourced, not executed."
    echo "Please run: source $(basename ${0})"
    exit 1
fi

# Get current folder name
CURRENT_FOLDER=${PWD##*/}
VENV_PATH="./"
VENV_NAME="$VENV_PATH/$CURRENT_FOLDER"

# Check if vPython path exists and is a directory
if [ -e "$VENV_PATH" ] && [ ! -d "$VENV_PATH" ]; then
    echo "Error: $VENV_PATH exists but is not a directory"
    echo "Please remove or rename the file and try again"
    return 1
fi

# Create vPython directory if it doesn't exist
if [ ! -d "$VENV_PATH" ]; then
    echo "Creating vPython directory..."
    if ! mkdir -p "$VENV_PATH"; then
        echo "Error: Failed to create directory $VENV_PATH"
        return 1
    fi
    echo "Created $VENV_PATH successfully"
fi

# Function to check if venv is active
is_venv_active() {
    if [[ -n "$VIRTUAL_ENV" ]]; then
        return 0  # true
    else
        return 1  # false
    fi
}

# Check if venv exists
if [ ! -d "$VENV_NAME" ]; then
    echo "Creating virtual environment '$CURRENT_FOLDER' in $VENV_PATH..."
    if ! python3 -m venv "$VENV_NAME"; then
        echo "Error: Failed to create virtual environment"
        return 1
    fi
    echo "Virtual environment created successfully!"
fi

# Check if venv is active
if is_venv_active; then
    echo "Deactivating virtual environment..."
    deactivate
    echo "Virtual environment deactivated!"
else
    echo "Activating virtual environment..."
    if [ -f "$VENV_NAME/bin/activate" ]; then
        source "$VENV_NAME/bin/activate"
        echo "Virtual environment activated!"
        echo "installing dependencies..."
        pip install -r requirements.txt
    else
        echo "Error: Activation script not found at $VENV_NAME/bin/activate"
        return 1
    fi
fi 