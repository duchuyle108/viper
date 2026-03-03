(*
  tank_level_controller.st

  Modbus mapping suggestion (0-based offsets; adjust in OpenPLC UI):
    Input Registers:
      IR0-IR1 : level (REAL, float32)
      IR2-IR3 : level_pct (REAL, float32)  (optional, not required for control)
    Holding Registers:
      HR0-HR1 : desired_level_min (REAL, float32)
      HR2-HR3 : desired_level_max (REAL, float32)
    Coils (PLC outputs):
      C0 : pump
      C1 : valve
*)

FUNCTION WordsToReal_BE : REAL
VAR_INPUT
  hi : WORD;   // MSW
  lo : WORD;   // LSW
END_VAR
VAR
  dw : DWORD;
END_VAR
dw := SHL(WORD_TO_DWORD(hi), 16) OR WORD_TO_DWORD(lo);
WordsToReal_BE := DWORD_TO_REAL(dw);
END_FUNCTION


PROGRAM tank_level_controller
VAR
  // ---- Raw input registers (process measurements) ----
  IR_level_hi     AT %IW0 : WORD;
  IR_level_lo     AT %IW1 : WORD;
  IR_levelpct_hi  AT %IW2 : WORD;
  IR_levelpct_lo  AT %IW3 : WORD;

  // ---- Raw holding registers (setpoints) ----
  HR_min_hi       AT %MW0 : WORD;
  HR_min_lo       AT %MW1 : WORD;
  HR_max_hi       AT %MW2 : WORD;
  HR_max_lo       AT %MW3 : WORD;

  // ---- Coils / outputs (PLC controls) ----
  Pump  AT %QX0.0 : BOOL := FALSE;
  Valve AT %QX0.1 : BOOL := FALSE;

  // ---- Decoded values ----
  level       : REAL;
  level_pct   : REAL;
  desired_min : REAL;
  desired_max : REAL;

  // ---- Simple hysteresis (engineering units of "level") ----
  h : REAL := 0.02;  // tune: small deadband in same units as level

  // ---- Internal latches (avoid chatter) ----
  fill_on  : BOOL := FALSE;
  drain_on : BOOL := FALSE;

  bounds_invalid : BOOL;
END_VAR

// Decode measurements/setpoints
level       := WordsToReal_BE(IR_level_hi, IR_level_lo);
level_pct   := WordsToReal_BE(IR_levelpct_hi, IR_levelpct_lo); // not required; kept for visibility
desired_min := WordsToReal_BE(HR_min_hi, HR_min_lo);
desired_max := WordsToReal_BE(HR_max_hi, HR_max_lo);

// Validate bounds
bounds_invalid := (desired_max <= desired_min);

// Fail-safe if invalid bounds: stop actuators
IF bounds_invalid THEN
  fill_on := FALSE;
  drain_on := FALSE;
ELSE
  // Fill control
  IF level < desired_min THEN
    fill_on := TRUE;
  ELSIF level >= (desired_min + h) THEN
    fill_on := FALSE;
  END_IF;

  // Drain control
  IF level > desired_max THEN
    drain_on := TRUE;
  ELSIF level <= (desired_max - h) THEN
    drain_on := FALSE;
  END_IF;
END_IF;

// Never fill and drain at the same time
IF fill_on AND drain_on THEN
  Pump := FALSE;
  Valve := FALSE;
ELSE
  Pump := fill_on;
  Valve := drain_on;
END_IF;

END_PROGRAM