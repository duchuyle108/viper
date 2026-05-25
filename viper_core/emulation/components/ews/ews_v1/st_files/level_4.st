PROGRAM PseudoUploadLevel4
VAR
    x : BOOL := FALSE;
    counter : INT := 0;
    level : INT := 50;
    alarm_high : BOOL := FALSE;
    alarm_low : BOOL := FALSE;
END_VAR

x := NOT x;
counter := counter + 1;

IF level > 80 THEN
    alarm_high := TRUE;
    alarm_low := FALSE;
ELSIF level < 20 THEN
    alarm_low := TRUE;
    alarm_high := FALSE;
ELSE
    alarm_high := FALSE;
    alarm_low := FALSE;
END_IF;

level := level + 1;

IF level > 100 THEN
    level := 0;
END_IF;

END_PROGRAM