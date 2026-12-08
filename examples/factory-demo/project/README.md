# sample-app

Tiny Python app with one seeded bug. `python3 -m pytest -q` fails on first run; the fix is in
`expected/`. Copy it somewhere and run the gate or the loop against the copy:

    cp -r examples/sample-app /tmp/sample && scripts/gate/run.sh /tmp/sample
