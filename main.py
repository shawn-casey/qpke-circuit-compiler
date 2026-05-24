from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
import hashlib
import numpy as np

# Resources used
# https://github.com/Qiskit/textbook/blob/main/notebooks/ch-algorithms/deutsch-jozsa.ipynb
# https://www.sharetechnote.com/html/QC/QuantumComputing_Gate_cZ.html
# https://github.com/qiskit-community/qiskit-community-tutorials/blob/master/awards/teach_me_qiskit_2018/cryptography/Cryptography.ipynb
# https://github.com/mrtkp9993/QuantumComputingExamples
# https://quantum.cloud.ibm.com/docs/en/api/qiskit/transpiler

# Toy data that can be used for future implementation
n = 2
d = 4  # 2^n
num_groups = 3
message = "A"

secret_key = "key123"
public_tag = "r456"

print(f"Message: '{message}' = {format(ord(message), '08b')}")
print(f"Secret key: {secret_key}")
print(f"Public tag: {public_tag}\n")


def F(k, r, g, x):
    """
    My implementation of a PRF that can be used in the future. Concatenates all 
    inputs (k, r, g, x) into a string, hashes it with SHA-256, takes the first 
    byte of the hash, and returns the least significant bit (0 or 1).
    """
    data = f"{k}{r}{g}{x}"
    digest = hashlib.sha256(data.encode()).digest()
    first_byte = digest[0]
    return first_byte & 1

F_TABLES = {
    0: [1, 0, 0, 1],  # flips |00>, |11>
    1: [0, 1, 1, 0],  # flips |01>, |10>
    2: [1, 1, 0, 0],  # flips |00>, |01>
}


def build_lookup_table(k, r, g):
    return F_TABLES.get(g)

def build_dj_phase_oracle(F_table, n=2):
    """
    Phase oracle implementing |x> → (-1)^{F_table[x]} |x>
    """
    oracle = QuantumCircuit(n, name="U_F")

    for x in range(2 ** n): # Goes through all states
        if F_table[x] == 1: # Only flips if it is 1
            # Convert |x> to |11> for phase flip
            for qubit in range(n):
                bit_value = (x >> qubit) & 1  # Extract the bit of x for this qubit (0 or 1)
                if bit_value == 0:
                    oracle.x(qubit) # If this qubit's bit is 0 in |x>, flip it so the state becomes |...1...>
                    # If x = 0 (|00>): both bits are 0 -> apply X on both qubits -> state becomes |11>.
                    # If x = 2 (|10>): bit pattern (q1=0, q1=1) -> apply X on qubit 0 only -> now also |11>.

            # Controlled-Z gate will only flip phase when both qubits are 1.

            # Apply multi-controlled Z to |11>
            # For 2 qubits: CZ = H(1) * CX(0,1) * H(1)
            oracle.h(1)
            oracle.cx(0, 1)
            oracle.h(1)
            
            # Bring back to original state
            for qubit in range(n):
                bit_value = (x >> qubit) & 1
                if bit_value == 0:
                    oracle.x(qubit)

    return oracle

def create_group_dj(k, r, g):
    """
    Creates a Deutsch-Jozsa circuit for group g with Hadamards and phase oracle.
    Returns the circuit and corresponding F_table.
    """
    F_table = build_lookup_table(k, r, g)
    qc = QuantumCircuit(n, name=f"PK_g{g}")
    qc.h([0, 1])
    oracle = build_dj_phase_oracle(F_table, n)
    qc.append(oracle, [0, 1])
    return qc, F_table

def encryption_circuit_delta_1():
    qc = QuantumCircuit(2, 2, name="Enc_delta=1")
    qc.h(0)
    qc.measure([0, 1], [0, 1])
    return qc

def encryption_circuit_delta_2():
    qc = QuantumCircuit(2, 2, name="Enc_delta=2")
    qc.h(1)
    qc.measure([0, 1], [0, 1])
    return qc

def encryption_circuit_delta_3():
    qc = QuantumCircuit(2, 2, name="Enc_delta=3")
    qc.swap(0, 1)
    qc.h(0)
    qc.measure([0, 1], [0, 1])
    return qc

encryption_circuits = {
    1: encryption_circuit_delta_1(),
    2: encryption_circuit_delta_2(),
    3: encryption_circuit_delta_3(),
}


# For each group, we build the phase oracle and verify it applies the correct
# phase flips. The oracle should map |x> -> (-1)^F(x) |x> for each basis state.

print("--ORACLES--")
for g in range(num_groups):
    # Generate the PRF-based lookup table for this group
    F_table_example = build_lookup_table(secret_key, public_tag, g)
    oracle = build_dj_phase_oracle(F_table_example, n)
    print(f"\nGroup {g}: F_table = {F_table_example}")
    print("Deutsch–Jozsa Oracle U_F:")
    print(oracle.draw(output="text"))
    
    # Verify oracle correctness by checking phase signs in superposition
    # Start with |+> state (equal superposition), apply oracle, check signs
    test_qc = QuantumCircuit(2)
    test_qc.h([0,1]) # Create uniform superposition: (|00> + |01> + |10> + |11>) / 2
    test_qc.append(oracle, [0,1])
    sv = Statevector.from_instruction(test_qc)
    
    print("Verification - amplitudes:")
    # Check that each basis state has the correct phase (+ or -)
    for i, amp in enumerate(sv.data):
        basis = format(i, '02b')
        expected_sign = -1 if F_table_example[i] == 1 else 1  # F=1 means phase flip
        actual_sign = np.sign(amp.real) if abs(amp.real) > 0.001 else np.sign(amp.imag)
        status = "Good" if actual_sign == expected_sign else "Bad"
        print(f"|{basis}> : {amp.real} : {status}")


# Display the three encryption operations

print("\n--Encryption Circuits--")
for delta in [1, 2, 3]:
    print(f"\ndelta = {delta}:")
    print(encryption_circuits[delta].draw(output="text"))


# Combine DJ oracle (group 0) with each encryption circuit to show the
# full encryption protocol: Hadamards -> Oracle -> Encryption -> Measurement

print("\n--Full Circuit--")
for delta in [1, 2, 3]:
    # Build DJ circuit for group 0 and compose with encryption
    demo_group, F_table = create_group_dj(secret_key, public_tag, 0)
    demo = demo_group.compose(encryption_circuits[delta])
    print(f"\nGroup 0, delta = {delta} (F_table: {F_table}):")
    print(demo.draw(output="text"))

"""
Circut optimization attemt

During development, we noticed the oracle construction generates redundant 
gate sequences (X-X pairs that cancel, repeated H-X-H-X patterns).

I looked into Qiskit's transpile() with custom PassManagers to 
algebraically simplify these circuits:
- CommutativeCancellation (to remove inverse gate pairs)
- Optimize1qGatesDecomposition (to merge single-qubit sequences)

What I found was that the transpiler optimized correctly but converted all gates to 
parameterized U(theta, phi ,lambda) rotations instead of preserving X/H/CX structure.

I learned that transpile() is designed for hardware compilation (mapping to native 
basis gates), not for human-readable logical simplification.

So there is still valuable for real quantum hardware such as optimizing 
for backend topology, reducing gate count on noisy devices, satisfying 
connectivity constraints, etc.

For this implementation, I kept the original oracle construction for clarity.
"""


"""
Future work: Generalizing to arbitrary n

Current implementation is hardcoded for n=2 qubits with 3 groups and we only have
delta values (1, 2, and 3).

Next steps to generalize:

1. Increase n:
   - For n=3: d=2^3=8, so delta (1,2,...,7)
   - For n=4: d=2^4=16, so delta (1,2,...,15)
   - General case: delta (1,2,...,2^n-1)

2. Generalize the oracle construction:
   - Current build_dj_phase_oracle works for any n by looping through 2^n states
   - Need to verify it scales properly. Can maybe do this by using an ancilla bit
     which is demoed in the DJ example github

3. Generalize encryption measurements:
   - Current encryption circuits are manually defined for delta=1,2,3
   - Need to programmatically generate circuits for any delta value

4. Allow user to test different (n, N) configurations:
   - Input: n (qubits per group), N (number of groups), message length
   - Run and compare gate counts, depths, error rates

5. Build automated parameter optimizer:
   - Test all feasible n values
   - Output recommended configuration based on available hardware constraints
   - Could even run tests on simulator to estimate actual noise
"""

# Shawn Casey 2025
# Questions: shawn.casey@uconn.edu 781-488-8928