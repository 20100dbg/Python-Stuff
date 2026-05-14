import argparse
import re
import string
import sys
from math import log
from random import randrange

"""
def build_frequency(txt, size=2):
    grams = {}
    mylen = len(txt) - (len(txt) % size)

    for i in range(0, mylen, size):
        chunk = txt[i:i+size]

        if chunk not in grams:
            grams[chunk] = 0

        grams[chunk] += 1

    return grams
"""

def build_frequency(txt, size=2):
    frq = [0] * pow(26, size)
    mylen = len(txt) - (len(txt) % size)
    alpha = string.ascii_lowercase

    for i in range(mylen):
        x = 0

        for j in range(size):
            x += alpha.find(txt[i+j]) * pow(26, j)

        frq[x] += 1

    for i in range(pow(26,size)):
        frq[i] = frq[i] / mylen

    return frq


def fitness(txt, size=2):
    frequencies = build_frequency(txt, size)
    result = 0
    mylen = len(txt) - (len(txt) % size)
    alpha = string.ascii_lowercase

    for i in range(mylen):
        x = 0

        for j in range(size):
            x += alpha.find(txt[i+j]) * pow(26, j)

        y = frequencies[x]
        if y == 0:
            result += -15
        else:
            result += log(y)

    result = result / mylen
    return result



def get_higher_items(grams, nb):
    max_chunks = []
    max_nb = []

    highest = 0

    for chunk in grams:
        if grams[chunk] > highest:
            highest = grams[chunk]

    while len(max_chunks) < nb:
        for chunk in grams:
            if grams[chunk] == highest and len(max_chunks) < nb:
                max_chunks.append(chunk)
                max_nb.append(grams[chunk])

        highest = highest -1

    return max_chunks, max_nb


def index_of_coincidence(text):
    counts = [0]*26
    alpha = string.ascii_lowercase
    for char in text:
        counts[alpha.index(char)] += 1
    number = 0
    total = 0

    for i in range(26):
        number += counts[i]*(counts[i]-1)
        total += counts[i]
    return 26*number / (total*(total-1))


def compute_coincidence(ciphertext):
    found = False
    period = 0
    while not found:
        period += 1
        slices = ['']*period

        for i in range(len(ciphertext)):
            slices[i%period] += ciphertext[i]
        sum = 0

        for i in range(period):
            sum += index_of_coincidence(slices[i])
            ioc = sum / period

        if ioc > 1.6:
            found = True

    return found, period


def vig_encode(plaintext, key):
     ciphertext = ""
     alpha = string.ascii_lowercase
     idx_key = 0

     for c in plaintext:

         if c in alpha:
             idx = alpha.find(c)
             idx2 = alpha.find(key[idx_key])

             idx = (idx + idx2) % len(alpha)
             ciphertext += alpha[idx]

             idx_key = (idx_key + 1) % len(key)

         else:
             ciphertext += c

     return ciphertext



def vig_decode(ciphertext, key):
     plaintext = ""
     alpha = string.ascii_lowercase
     idx_key = 0

     for c in ciphertext:

         if c in alpha:
             idx = alpha.find(c)
             idx2 = alpha.find(key[idx_key])

             idx = (len(alpha) + (idx - idx2)) % len(alpha)
             plaintext += alpha[idx]

             idx_key = (idx_key + 1) % len(key)

         else:
             plaintext += c

     return plaintext


def compute_key(cipher, plain):
    key = ""
    alpha = string.ascii_lowercase

    for i in range(len(cipher)):
         idx = alpha.find(cipher[i])
         idx2 = alpha.find(plain[i])

         idx = (len(alpha) + (idx - idx2)) % len(alpha)
         key += alpha[idx]

    return key


def crib(cipher, plain):

    for i in range(0, len(cipher), len(plain)):
        chunk = cipher[i:i+len(plain)]
        decrypted = vig_decode(chunk, plain)
        print(decrypted)


def variational(period, ciphertext):
    alpha = string.ascii_lowercase
    key = ['A']*period
    fit = -99 # some large negative number

    while fit < -10:
        K = key[:]
        x = randrange(period)

        for i in range(26):
            K[x] = alpha[i]
            pt = vig_decode(ciphertext,K)
            F = fitness(pt)

            if (F > fit):
                key = K[:]
                fit = F

    plaintext = vig_decode(ciphertext,key)
    print(plaintext)



"""
x = vig_encode("ceci est un simple test rien de spécial", "pass")
print(vig_decode(x, "pass"))
"""

#crib
#encode
#decode

"""
if len(sys.argv) == 3:
    cipher = sys.argv[1]
    plain = sys.argv[2]

    key = compute_key(cipher, plain)
    print(key)
    exit()


elif len(sys.argv) == 2:
    print("Usage: python solver.py FILE")
    exit()
"""

file = sys.argv[1]
with open(file, 'r') as f:
    txt = f.read()

txt_lower = txt.lower()
txt_letters = re.sub('[^a-z]', '', txt_lower)


found, period = compute_coincidence(txt_letters)
#crib(txt_letters, "hacker")

variational(period, txt_letters)


frequencies = build_frequency(txt)
#print(frequencies)
print(get_higher_items(frequencies, 5))


twograms = build_frequency(txt, 2)
#print(twograms)
print(get_higher_items(twograms, 5))

threegrams = build_frequency(txt, 3)
#print(threegrams)
print(get_higher_items(threegrams, 5))

fourgrams = build_frequency(txt, 4)
#print(fourgrams)
print(get_higher_items(fourgrams, 5))

