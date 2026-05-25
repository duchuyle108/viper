PROGRAM PseudoUploadLevel5
VAR
    cycle_count : INT := 0;
    simulated_level : INT := 50;
    min_level : INT := 20;
    max_level : INT := 80;
    pump_command : BOOL := FALSE;
    valve_command : BOOL := FALSE;
    high_alarm : BOOL := FALSE;
    low_alarm : BOOL := FALSE;
END_VAR

cycle_count := cycle_count + 1;

IF simulated_level <= min_level THEN
    pump_command := TRUE;
    valve_command := FALSE;
ELSIF simulated_level >= max_level THEN
    pump_command := FALSE;
    valve_command := TRUE;
END_IF;

IF pump_command THEN
    simulated_level := simulated_level + 1;
END_IF;

IF valve_command THEN
    simulated_level := simulated_level - 1;
END_IF;

high_alarm := simulated_level >= 90;
low_alarm := simulated_level <= 10;

IF simulated_level > 100 THEN
    simulated_level := 100;
END_IF;

IF simulated_level < 0 THEN
    simulated_level := 0;
END_IF;

END_PROGRAM