rules = [
    '60-upower-battery.rules',
    '95-upower-wup.rules',
    '95-upower-hid.rules',
]

hwdb = [
    '95-upower-hid.hwdb',
    '60-upower-battery.hwdb',
]

if os_backend == 'linux'
    install_data(
        rules,
        install_dir: udevrulesdir,
    )

    install_data(
        hwdb,
        install_dir: udevhwdbdir,
    )

    systemd_hwdb = find_program('systemd-hwdb', required: false)
    if systemd_hwdb.found()
        python3 = find_program('python3')
        test('battery-hwdb',
            python3,
            args: [
                files('test-battery-hwdb.py'),
                systemd_hwdb.full_path(),
                files('60-upower-battery.hwdb'),
            ],
        )
    endif
endif
