# FinSpect

**FinSpect** is a Linux process inspection and information collection CLI tool built with Python.

It collects and presents information about running processes, including process identity, execution details, network connections, file descriptors, parent relationships, and resource consumption.

The goal is to provide a compact and readable overview of a process without requiring users to manually inspect multiple `/proc` entries or execute several system utilities.

## Features

- **Process Identity**: Inspect process name, PID, status, and owner.
- **Execution Details**: Inspect executable path, command line, working directory, and start time.
- **Network Connections**: Inspect listening ports and established connections.
- **File Descriptors**: Collect file descriptor information.
- **Parent Relationships**: Inspect the relationship between a process and its parent.
- **Resource Consumption**: Inspect CPU usage, memory usage, threads, file descriptors count, and I/O counters.
- **Multiple Output Formats**: Display results in the terminal or JSON format.
- **Selective Collection**: Collect only the information categories you need.

## Requirements

- Linux
- Python
- [uv](https://docs.astral.sh/uv/)
- Process access permissions appropriate for the information being inspected

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd finspect
```

Install project dependencies:

```bash
uv sync
```

Run FinSpect:

```bash
uv run finspect --help
```

> Replace `<repository-url>` with the actual repository URL.

## Usage

### Inspect a process

Provide a PID to inspect a running process:

```bash
uv run finspect 4586
```

By default, FinSpect collects all available categories.

### Select collection categories

Use `-c` or `--collect` to select which categories should be collected.

```bash
uv run finspect 4586 -c network resource
```

Available categories:

| Category | Description |
|---|---|
| `all` | Collect all categories |
| `identity` | Process identity information |
| `execution` | Execution details |
| `network` | Network connections |
| `files` | File descriptor information |
| `parent` | Parent process relationship |
| `resource` | Resource consumption |

Example: collect only network information.

```bash
uv run finspect 4586 -c network
```

### List running processes

List all running processes:

```bash
uv run finspect --list
```

Filter processes by name:

```bash
uv run finspect --list python
```

The filter is matched against the process name.

### Choose an output format

FinSpect supports terminal and JSON output.

Terminal output:

```bash
uv run finspect 4586 -o terminal
```

JSON output:

```bash
uv run finspect 4586 -o json
```

## Command Reference

```text
finspect [OPTIONS] [PID]
```

| Option | Description |
|---|---|
| `-l`, `--list [FILTER]` | List running processes, optionally filtered by name |
| `-c`, `--collect CATEGORY...` | Select collection categories |
| `-o`, `--output FORMAT` | Select output format |
| `-h`, `--help` | Display help information |

**Arguments**

| Argument | Description |
|---|---|
| `PID` | Process ID to inspect. Required unless `--list` is used. |

## Example Output

Example of terminal output:

```text
FinSpect · PID 4586

PROCESS
  pycharm (4586) · sleeping · silence-suzuka
  Parent: Hyprland (996)
  Executable: /usr/share/pycharm/bin/pycharm
  Command: /usr/share/pycharm/bin/pycharm
  Working directory: /home/silence-suzuka
  Started: 2026-12-12 12:08:15

RESOURCE
  CPU: 0.0%
  Memory: 1.8 GiB (11.7%)
  Threads: 136
  File descriptors: 288
  I/O: Read 923.1 MiB · Written 322.6 MiB

NETWORK
  Listening ports
    [::ffff:127.0.0.1]:63342
```

*Values above are illustrative and depend on the inspected process.*

## Project Structure

```text
src/
└── finspect/
    ├── cli.py
    ├── main.py
    │
    ├── collector/
    │   ├── collector.py
    │   ├── execution.py
    │   ├── file_descriptor.py
    │   ├── identity.py
    │   ├── list.py
    │   ├── networks.py
    │   ├── parents.py
    │   └── resources.py
    │
    └── reporters/
        ├── json.py
        └── terminal.py
```

### Architecture

FinSpect separates data collection from output presentation.

**1. CLI**

Responsible for parsing command-line arguments and deciding which operation should run.

**2. Collector**

Responsible for retrieving process information using `psutil`.

Each collector module handles a specific responsibility:

| Module | Responsibility |
|---|---|
| `identity.py` | Process identity |
| `execution.py` | Execution information |
| `networks.py` | Network connections |
| `file_descriptor.py` | File descriptor information |
| `parents.py` | Parent process relationship |
| `resources.py` | Resource consumption |
| `list.py` | Running process listing |
| `collector.py` | Coordinates data collection |

**3. Reporters**

Responsible for presenting collected data.

- `terminal.py`: Human-readable terminal output using Rich.
- `json.py`: Machine-readable JSON output.

### Execution Flow

```text
User Command
     |
     v
    CLI
     |
     v
Parse Arguments
     |
     v
Validate PID
     |
     v
Collector
     |
     +---- Identity
     +---- Execution
     +---- Network
     +---- File Descriptors
     +---- Parent Relationships
     +---- Resources
     |
     v
Collected Data
     |
     v
   Reporter
     |
     +---- Terminal
     |
     +---- JSON
```

## Permissions and Limitations

Some process information may require elevated permissions.

For example, inspecting processes owned by other users can be restricted by Linux permissions and kernel security settings.

FinSpect uses `psutil` to access process information. The availability of individual fields depends on operating-system permissions and process state.

A process may also terminate while FinSpect is collecting its information. In such cases, some data may be unavailable.

## Dependencies

- **Python**: Application runtime.
- **psutil**: Process and system information collection.
- **Rich**: Terminal output formatting.

## License

License information has not yet been specified.
