## Wordlist Generator

A simple Python wordlist generator that combines custom values, files, character sets and ranges to generate wordlist entries.

#### Features
- Combine multiple input sources.
- Generate all possible combinations.
- Permute all or only selected columns.
- Read values from files, with optional transformations.
- Generate character sets and numerical ranges.
- Write output to a file or stdout.


#### Installation
No dependencies required, just Python 3.

```bash
wget https://raw.githubusercontent.com/20100dbg/Python-Stuff/refs/heads/master/WordlistGenerator/genwl.py
chmod +x genwl.py
```

#### Usage
```bash
./genwl.py [-p PERMUTE] [-o OUTPUT] -c [COLUMNS]
```

#### Arguments
|Argument  |  Description| Example|
| -------- | ------- | ------- |
|-c, --columns |  Input columns (required)| w=January r=2020-2026 s='!*-'|
|-p, --permute  | Permute all columns or selected columns|1,2|
|-o, --output  |  Output file (default: stdout)|wordlist.txt|
|-h, --help | Display help||

#### Column types

Each column is defined using a flag:

|Flag  |  Description | Example|
| -------- | ------- | ------- |
|w= | Single word | w=admin|
|s= | Split characters  |  s=abc123|
|r= | Numerical range | r=1-100|
|f= | Read from file | f=words.txt|
|c= | Character class | c=digits|

#### File input supports optional transformations:

- l : lowercase
- u : uppercase
- c : capitalize
- r : reverse

Example: f=words.txt:l

#### Character classes

|Class  |  Description |
| -------- | ------- | 
|ascii_letters or letters or alpha | [a-zA-Z] |
|ascii_lowercase or lower or l | [a-z] |
|ascii_uppercase or upper or u | [A-Z] |
|digits or d | [0-9] |
|hexdigits or h | [0-9a-fA-F] |
|punctuation | !"#$%&'()*+,-./:;<=>?@[\\]^_`{\|}~ |
|printable | 0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!"#$%&'()*+,-./:;<=>?@[\\]^_`{\|}~ \t\n\r\x0b\x0c |


You can combine classes using + and repeat them using *.

Example: c=lower+digits*3

#### Permutations
- No -p: Generate standard combinations.
- -p all: Permute all columns.
- -p 1,2: Permute selected columns (1-based indexes).


#### Examples

```bash
# Generate combinations:
./genwl.py -c w=admin s=123

# Generate all column permutations:
./genwl.py -p all -c s=abc s=xyz s=123

# Generate a numerical range:
./genwl.py -c f=months.txt r=2020-2026

# Generate three lowercase/digit columns:
./genwl.py -c c=lower*2+digits*3

# Read from a file and transform its contents:
./genwl.py -c f=words.txt:l

# Save output to a file:
./genwl.py -o wordlist.txt -c w=admin s=123
```