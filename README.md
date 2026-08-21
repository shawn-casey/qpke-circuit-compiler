# qpke-circuit-compiler

This is a small prototype exploring quantum public-key encryption (QPKE), built with Qiskit. It started as a research add-on to ["Quantum Public Key Encryption for NISQ Devices"](https://arxiv.org/pdf/2509.17758), which proposes a practical QPKE scheme built around small groups of qubits and a quantum-secure pseudorandom function. This repo is an attempt to play with that idea in code, using a Deutsch–Jozsa-style phase oracle, driven by a PRF, as the basis for a group-specific encryption scheme.

It's a single script (`main.py`) written to test out the idea, not a finished or production-ready library.

## How it works

The script starts with some toy inputs: a message, a secret key, and a public tag. It uses those to build a pseudorandom function `F(k, r, g, x)`, which just hashes the inputs together with SHA-256 and pulls out a single bit. That bit determines whether a given basis state gets a phase flip.

From there, it builds a phase oracle for each of three "groups," where the oracle applies `|x⟩ → (-1)^F(x) |x⟩` using X and controlled-Z gates. To check the oracles are actually correct, the script puts the qubits into superposition, runs the oracle, and checks that each basis state ended up with the sign it was supposed to.

On top of that, there are three simple "encryption" circuits (labeled delta = 1, 2, 3), which just apply a mix of Hadamard and SWAP gates before measuring. The script composes a group's oracle with each of these encryption circuits to show what the full pipeline looks like: Hadamards, then the oracle, then encryption, then measurement.

## Running it

You'll need Python 3.9 or newer, along with Qiskit and NumPy:

```bash
pip install qiskit numpy
```

Then just run:

```bash
python main.py
```

It'll print out the oracle for each group along with a verification check, the three encryption circuits, and the full combined circuits for each delta value.

## What's in the repo

Just one file — `main.py`. Everything (the PRF, the oracle construction, the verification logic, and the demo circuits) lives in there for now.

## Current limitations

Right now everything is hardcoded for 2 qubits, 3 groups, and delta values of 1, 2, or 3. There was also an attempt to clean up the circuits using Qiskit's `transpile()`, but it ended up converting the gates into parameterized rotations instead of keeping the clean X/H/CX structure, so the original version was kept since it's easier to read.

## What's next

The plan is to generalize this beyond 2 qubits, generate the encryption circuits programmatically instead of hardcoding them, and eventually let you configure different qubit counts and group sizes to compare gate counts and error rates. Longer term, the idea is to have something that can recommend a good configuration based on the hardware you're targeting.

## Author

Shawn Casey, 2025
