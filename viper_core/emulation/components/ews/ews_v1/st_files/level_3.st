PROGRAM PseudoUploadLevel3
VAR
    x : BOOL := FALSE;
    counter : INT := 0;
    level : INT := 50;
END_VAR

x := NOT x;
counter := counter + 1;

IF level > 80 THEN
    level := 0;
ELSE
    level := level + 1;
END_IF;

END_PROGRAM