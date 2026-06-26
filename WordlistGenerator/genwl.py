import sys
import string
import itertools
import argparse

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

    handle = open(filename, 'w') if filename != "-" else sys.stdout
    for arr in build_columns_permutations(arrays, columns):
        for p in itertools.product(*arr):
            handle.write(''.join(p) + '\n')

    if handle is not sys.stdout:
        handle.close()

def get_alphabet_from_class(class_name):
    if class_name == "ascii_letters" or class_name == "letters":
        return string.ascii_letters
    elif class_name == "ascii_lowercase" or class_name == "lower":
        return string.ascii_lowercase
    elif class_name == "ascii_uppercase" or class_name == "upper":
        return string.ascii_uppercase
    elif class_name == "digits" or class_name == "digits":
        return string.digits
    elif class_name == "hexdigits" or class_name == "hexdigits":
        return string.hexdigits
    elif class_name == "punctuation" or class_name == "punctuation":
        return string.punctuation
    elif class_name == "printable" or class_name == "printable":
        return string.printable
    else:
        return ""

def parse_custom_args(args):
    arrays = []

    for arg in args:
        flag = arg[0:1]
        value = arg[2:]

        if flag == "f":
            wordlist = open(value, 'r').read().splitlines()

        else:
            if flag == "r":
                range_arr = value.split('-')
                if len(range_arr) == 1:
                    range_arr.insert(0, '0')

                wordlist = [str(x) for x in range(int(range_arr[0]), int(range_arr[1])+1)]

            elif flag == "c":
                class_args = value.split('*')
                classes = class_args[0].split('+')
                nb = 1 if len(class_args) == 1 else int(class_args[1])

                alpha = "".join([get_alphabet_from_class(c) for c in classes])

                #remove duplicates and sort because set -> list randomly scrambles order
                tmp_alpha = list(set(alpha))
                tmp_alpha.sort()
                alpha = "".join(tmp_alpha)

                for _ in range(nb):
                    arrays.append(alpha)

                continue

            elif flag == "w":
                wordlist = [value]

            elif flag == "s":
                wordlist = value

            else:
                continue

            wordlist = list(wordlist)

        arrays.append(wordlist)

    return arrays


parser = argparse.ArgumentParser(formatter_class=argparse.RawTextHelpFormatter)
parser.add_argument("-p", "--permute", metavar='', help="Columns to permute: all or x,y or x,y,z,...")
parser.add_argument("-o", "--output", metavar='', required=True, help="File to write")
parser.add_argument("-c", "--columns", metavar='', required=True, nargs=argparse.REMAINDER,
    help="""f=FILENAME\t\t\tf=wordlist.txt\t\tRead a file, each line as a value
r=START-END or r=END\tr=1000-2000 or r=10\tGenerates a range from START to END or from 0 to END
w=WORD\t\t\tw=Passw0rd123\t\tUse WORD, as is
s=CHARS\t\t\ts=abc^@'123\t\tSplit every char in CHARS
c=CLASS or c=CLASS*x\tc=digits or c=digits*3\tPython's string contants: 
                                                                        ascii_letters   ascii_lowercase ascii_uppercase
                                                                        digits          hexdigits       punctuation
                                                                        printable
    """)

args, custom = parser.parse_known_args()

arrays = parse_custom_args(args.columns)

if args.permute == "all":
    every_permutations(arrays, args.output)

elif not args.permute:
    classic_permutations(arrays, args.output)

elif "," in args.permute:
    columns_permutations(arrays, args.permute, args.output)

else:
    parser.print_help()