cmake_minimum_required(VERSION 3.20)
project(dungeon_rts NONE)  # nincs C/C++ fordítás, csak feladatok

# --- Python keresés (a venv létrehozásához) ---
find_package(Python3 COMPONENTS Interpreter REQUIRED)

# --- Elérési utak ---
set(VENV_DIR "${CMAKE_SOURCE_DIR}/.venv")
set(VENV_PY  "${VENV_DIR}/bin/python")
set(VENV_PIP "${VENV_DIR}/bin/pip")
set(REQ_STAMP "${CMAKE_BINARY_DIR}/requirements.stamp")

# --- venv létrehozása (ha hiányzik) ---
add_custom_command(
  OUTPUT "${VENV_DIR}/bin/activate"
  COMMAND "${Python3_EXECUTABLE}" -m venv "${VENV_DIR}"
  COMMENT "Creating virtualenv at ${VENV_DIR}"
)

add_custom_target(venv
  DEPENDS "${VENV_DIR}/bin/activate"
)

# --- csomagok telepítése (requirements.txt alapján) ---
add_custom_command(
  OUTPUT "${REQ_STAMP}"
  DEPENDS venv "${CMAKE_SOURCE_DIR}/requirements.txt"
  COMMAND "${VENV_PIP}" install --upgrade pip setuptools wheel
  COMMAND "${VENV_PIP}" install -r "${CMAKE_SOURCE_DIR}/requirements.txt"
  COMMAND "${CMAKE_COMMAND}" -E touch "${REQ_STAMP}"
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  COMMENT "Installing Python requirements"
)

add_custom_target(venv_install
  DEPENDS "${REQ_STAMP}"
)

# --- futtatás (python -m game.app) ---
add_custom_target(run
  COMMAND "${VENV_PY}" -m game.app
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
  COMMENT "Running game.app"
)

# --- teszt / fmt / lint ---
add_custom_target(pytest
  COMMAND "${VENV_PY}" -m pytest -q
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
)

add_custom_target(fmt
  COMMAND "${VENV_PY}" -m black game tests
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
)

add_custom_target(lint
  COMMAND "${VENV_PY}" -m ruff check game tests
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
)

# --- tactics demo futtatása ---
add_custom_target(battle_demo
  COMMAND "${VENV_PY}" -m game.battle_demo
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
  COMMENT "Running Tactics Battle Demo"
)

# --- modular tactics demo ---
add_custom_target(tactics_demo
  COMMAND "${VENV_PY}" -m game.app
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  DEPENDS venv_install
  COMMENT "Running modular Tactics Demo (game.app)"
)
