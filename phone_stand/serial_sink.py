"""Output the one-byte L/R/N protocol to a real or simulated serial port."""

from __future__ import annotations

from typing import Protocol

from phone_stand.controller import MotorCommand


class CommandSink(Protocol):
    description: str

    def send(self, command: MotorCommand) -> None: ...

    def close(self) -> None: ...


class DryRunSink:
    description = "dry-run stdout"

    def send(self, command: MotorCommand) -> None:
        print(f"SEND {command.value}", flush=True)

    def close(self) -> None:
        return None


class SerialSink:
    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0) -> None:
        import serial

        self.description = f"serial {port} @ {baudrate}"
        self._serial = serial.Serial(port=port, baudrate=baudrate, timeout=timeout)

    def send(self, command: MotorCommand) -> None:
        # The Arduino sketch consumes one byte at a time; do not append a line
        # ending or it will be interpreted as an ERROR byte.
        self._serial.write(command.value.encode("ascii"))
        self._serial.flush()

    def close(self) -> None:
        if self._serial.is_open:
            self._serial.close()

