#!/usr/bin/env python3
import argparse
import itertools
import os
import string
import sys

def classic_permutations(arrays, filename):
    handle = open(filename, 'w') if filename != "-" else sys.stdout

    for p in itertools.product(*arrays):
        handle.write(''.join(p) + '\n')

    if handle is not sys.stdout:
        handle.close()


def every_permutations(arrays, filename):
    handle = open(filename, 'w') if filename != "-" else sys.stdout

    for arr in itertools.permutations(arrays):
        for p in itertools.product(*arr):
            handle.write(''.join(p) + '\n')

    if handle is not sys.stdout:
        handle.close()


def build_columns_permutations(arrays, columns):
    all_ids = list(range(len(arrays)))
    permutations_list = []

    # rebuild arrays using idx

    for p_ids in itertools.permutations(columns):
        p_ids_id = 0
        current_list = []

        for idx in all_ids:
            if idx not in columns:
                current_list.append(idx)
            else:
                current_list.append(p_ids[p_ids_id])
                p_ids_id += 1

        permutations_list.append(current_list)


    for cols in permutations_list:
        new_array = []
        
        for c in cols:
            new_array.append(arrays[c])
        yield new_array


def columns_permutations(arrays, columns, filename):
    columns = [int(col)-1 for col in columns.split(',')]

    if max(columns)+1 > len(arrays):
        error(f"Column {max(columns)+1} not found")

    handle = open(filename, 'w') if filename != "-" else sys.stdout
    for arr in build_columns_permutations(arrays, columns):
        for p in itertools.product(*arr):
            handle.write(''.join(p) + '\n')

    if handle is not sys.stdout:
        handle.close()

def get_alphabet_from_class(class_name):
    if class_name in ["ascii_letters", "letters", "alpha"]:
        return string.ascii_letters
    elif class_name in ["ascii_lowercase", "lower", "l"]:
        return string.ascii_lowercase
    elif class_name in ["ascii_uppercase", "upper", "u"]:
        return string.ascii_uppercase
    elif class_name in ["digits", "d"]:
        return string.digits
    elif class_name in ["hexdigits", "hex", "h"]:
        return string.hexdigits
    elif class_name == "punctuation":
        return string.punctuation
    elif class_name == "printable":
        return string.printable
    else:
        return ""

def error(msg):
    print(msg)
    exit(1)

def parse_custom_args(args):
    arrays = []

    for arg in args:

        flag_start = 1 if arg[0] == "-" else 0

        flag = arg[flag_start:flag_start+1]
        value = arg[flag_start+2:]


        if flag == "f":
            file_arr = value.split(':')

            if not os.path.isfile(file_arr[0]):
                error(f"{file_arr[0]} file not found")

            if len(file_arr) > 1:

                if file_arr[1] not in "lucr":
                    print(f"Tweak {file_arr[1]} unknown, ignoring")
                wordlist = []

                for line in open(file_arr[0], 'r').read().splitlines():
                    if file_arr[1] == 'l':
                        wordlist.append(line.lower())
                    elif file_arr[1] == 'u':
                        wordlist.append(line.upper())
                    elif file_arr[1] == 'c':
                        wordlist.append(line.capitalize())
                    elif file_arr[1] == 'r':
                        wordlist.append(line[::-1])
                    else:
                        wordlist.append(line)

            else:
                wordlist = open(file_arr[0], 'r').read().splitlines()

        elif flag == "r":
            range_arr = value.split('-')
            if len(range_arr) == 1:
                range_arr.insert(0, '0')

            try:
                range_start = int(range_arr[0])
                range_end = int(range_arr[1])
            except Exception as e:
                error(f"{value} is not a valid range (not an integer ?)")

            wordlist = [str(x) for x in range(range_start, range_end+1)]

        elif flag == "c":
            classes = value.split('+')

            for tmp_class in classes:
                tmp_multiplier = tmp_class.split('*')
                c = tmp_multiplier[0]
                multiplier = 1 if len(tmp_multiplier) == 1 else int(tmp_multiplier[1])

                for _ in range(multiplier):
                    alpha = get_alphabet_from_class(c)
                    arrays.append(alpha)

            continue

        elif flag == "w":
            wordlist = [value]

        elif flag == "s":
            wordlist = list(value)

        else:
            print(f"Flag {flag} unknown, ignoring {flag}={value}")
            continue

        arrays.append(wordlist)

    return arrays


def print_columns_help():
    return """
f=FILE or f=FILE:x\tf=wordlist.txt:l\tRead a file, each line as a value, with optional tweak :
    l = lower
    u = upper
    c = capitalize
    r = reverse

c=CLASS or c=CLASS*x\tc=digits c=lower*3 c=lower+digits*2\tPython's string contants: 
    ascii_letters, letters, alpha : [a-zA-Z]
    ascii_lowercase, lower, l : [a-z]
    ascii_uppercase, upper, u : [A-Z]
    digits, d : [0-9]
    hexdigits, h : [0-9a-fA-F]
    punctuation : !"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~
    printable : 0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~ \\t\\n\\r\\x0b\\x0c

r=START-END or r=END\tr=1000-2000 or r=10\tGenerates a range from START to END or from 0 to END

w=WORD\t\t\tw=Passw0rd123\t\tUse WORD, as is

s=CHARS\t\t\ts=abc^@'123\t\tSplit every char in CHARS

Examples:

./genwl.py -c f=months.txt r=2020-2026
./genwl.py -p 1,2 -c w=john w=doe c=digits
./genwl.py -p 1,3 -c w=john s=. w=doe s=123
./genwl.py -c c=lower+digits*2
"""

parser = argparse.ArgumentParser(description="Wordlist generator", add_help=False)
parser.add_argument("-p", "--permute", metavar='', help="Columns to permute: all or x,y or x,y,z,...")
parser.add_argument("-o", "--output", metavar='', default="-", help="File to write")
parser.add_argument("-c", "--columns", metavar='', help="", nargs=argparse.REMAINDER)
parser.add_argument("-h", "--help", action="store_true", help=argparse.SUPPRESS)

args, custom = parser.parse_known_args()

if not args.help and not args.columns:
    print("-c/--columns argument is required\n")
    args.help = True

if args.help:
    parser.print_help()
    print(print_columns_help())
    exit()


arrays = parse_custom_args(args.columns)

if args.permute == "all":
    every_permutations(arrays, args.output)

elif not args.permute:
    classic_permutations(arrays, args.output)

elif "," in args.permute:
    columns_permutations(arrays, args.permute, args.output)

else:
    parser.print_help()