PROGRAM WaterTank

VAR
    (* Input registers from water tank device *)
    level AT %IW100 : INT;
    level_pct AT %IW101 : INT;

    (* Runtime configurable thresholds *)
    (* Initialised from environment variables during container startup *)
    (* Can later be overwritten via Modbus TCP/HMI *)
    min_level AT %MW0 : INT := 30;
    max_level AT %MW1 : INT := 70;

    (* Actuator outputs *)
    Pump AT %QX100.0 : BOOL;
    Valve AT %QX100.1 : BOOL;
END_VAR

(* Tank control logic *)
IF level_pct < min_level THEN

    (* Fill tank *)
    Pump := TRUE;
    Valve := FALSE;

ELSIF level_pct > max_level THEN

    (* Drain tank *)
    Pump := FALSE;
    Valve := TRUE;

ELSE

    (* Idle zone *)
    Pump := FALSE;
    Valve := FALSE;

END_IF;

END_PROGRAM

CONFIGURATION Config0
    RESOURCE Res0 ON PLC
        TASK Main(INTERVAL := T#1000ms, PRIORITY := 0);
        PROGRAM Inst0 WITH Main : WaterTank;
    END_RESOURCE
END_CONFIGURATION