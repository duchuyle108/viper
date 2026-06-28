import os
import random
import string


def generate_so_payload(size_kb: int) -> bytes:
    return os.urandom(size_kb * 1024)


def generate_st_program() -> str:
    suffix = "".join(
        random.choice(string.ascii_lowercase)
        for _ in range(8)
    )

    return f"""
        PROGRAM attack_{suffix}
        VAR
        x : INT := 0;
        END_VAR
        
        x := x + 1;
        END_PROGRAM
    """.strip()