STEALTH_PROFILES = {
    1: {
        "name": "noisy",

        # nmap scan_network behaviour
        "nmap_timing": "-T5",
        "nmap_ports": "1-700,8080,8443",
        "nmap_extra_args": ["-sS", "-sV", "-O"],
        "nmap_max_hosts": None,
        "nmap_timeout_seconds": 30,

        # scan_host behaviour
        "host_scan_port_pool": list(range(1, 1001)) + [
            1025, 1080, 1433, 1521, 1723, 1883, 2049, 3306,
            3389, 4840, 5000, 5432, 5900, 5985, 6379,
            8000, 8080, 8443, 8888, 9000, 10000,
        ],
        "host_scan_ports_min": 100,
        "host_scan_ports_max": 300,
        "host_scan_required_ports": [22, 23, 139, 445, 8080],
        "host_scan_actions_min": 4,
        "host_scan_actions_max": 8,

        # Hydra brute-force behaviour
        "hydra_tasks": 32,
        "hydra_timeout_seconds": 20,
        "hydra_user_count_min": 45,
        "hydra_user_count_max": 60,
        "hydra_password_count_min": 40,
        "hydra_password_count_max": 50,
        "hydra_stop_early_probability": 0.1,
        "hydra_verbose_probability": 0.7,

        # Exploit/manipulation behaviour
        "payload_size_kb": [256, 512, 1024],
        "ews_main_actions_min": 1,
        "ews_main_actions_max": 3,
        "extra_noise_actions_min": 8,
        "extra_noise_actions_max": 16,
        "hmi_parameter_changes_min": 15,
        "hmi_parameter_changes_max": 30,
    },
    2: {
        "name": "normal",

        # nmap scan_network behaviour
        "nmap_timing": "-T4",
        "nmap_ports": "1-400,22,23,80,139,443,445,502,8080,8443",
        "nmap_extra_args": ["-sS", "-sV"],
        "nmap_max_hosts": 64,
        "nmap_timeout_seconds": 22,

        # scan_host behaviour
        "host_scan_port_pool": list(range(1, 201)) + [
            389, 443, 445, 465, 502, 514, 587, 631,
            993, 995, 1025, 1080, 1433, 1883, 3306,
            3389, 4840, 5000, 5432, 5900, 5985,
            8000, 8080, 8443, 8888, 9000,
        ],
        "host_scan_ports_min": 70,
        "host_scan_ports_max": 150,
        "host_scan_required_ports": [22, 23, 445, 8080],
        "host_scan_actions_min": 4,
        "host_scan_actions_max": 12,

        # Hydra brute-force behaviour
        "hydra_tasks": 16,
        "hydra_timeout_seconds": 12,
        "hydra_user_count_min": 20,
        "hydra_user_count_max": 40,
        "hydra_password_count_min": 20,
        "hydra_password_count_max": 30,
        "hydra_stop_early_probability": 0.2,
        "hydra_verbose_probability": 0.4,

        # Exploit/manipulation behaviour
        "payload_size_kb": [64, 128, 256],
        "ews_main_actions_min": 1,
        "ews_main_actions_max": 2,
        "extra_noise_actions_min": 5,
        "extra_noise_actions_max": 10,
        "hmi_parameter_changes_min": 10,
        "hmi_parameter_changes_max": 20,
    },
    3: {
        "name": "stealthy",

        # nmap scan_network behaviour
        "nmap_timing": "-T3",
        "nmap_ports": "1-200,22,23,80,443,445,8080",
        "nmap_extra_args": ["-sT"],
        "nmap_max_hosts": 16,
        "nmap_timeout_seconds": 18,

        # scan_host behaviour
        "host_scan_port_pool": [
            20, 21, 22, 23, 25, 53, 69, 80, 110, 111,
            123, 135, 139, 143, 161, 389, 443, 445,
            465, 502, 514, 587, 631, 993, 995,
            1025, 1080, 1883, 3306, 3389, 4840,
            5000, 5432, 5900, 5985, 8000, 8080,
            8443, 8888, 9000,
        ],
        "host_scan_ports_min": 50,
        "host_scan_ports_max": 120,
        "host_scan_required_ports": [22, 23, 445],
        "host_scan_actions_min": 2,
        "host_scan_actions_max": 4,

        # Hydra brute-force behaviour
        "hydra_tasks": 16,
        "hydra_timeout_seconds": 8,
        "hydra_user_count_min": 15,
        "hydra_user_count_max": 30,
        "hydra_password_count_min": 10,
        "hydra_password_count_max": 20,
        "hydra_stop_early_probability": 0.4,
        "hydra_verbose_probability": 0.1,

        # Exploit/manipulation behaviour
        "payload_size_kb": [16, 32, 64],
        "ews_main_actions_min": 1,
        "ews_main_actions_max": 1,
        "extra_noise_actions_min": 4,
        "extra_noise_actions_max": 8,
        "hmi_parameter_changes_min": 6,
        "hmi_parameter_changes_max": 12,
    },
}


def get_stealth_profile(level: int) -> dict:
    if level not in STEALTH_PROFILES:
        raise ValueError("stealth_level must be 1, 2, or 3")

    return STEALTH_PROFILES[level]