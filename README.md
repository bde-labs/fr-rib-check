Check one saved French RIB: 23 characters, a nine-column letter table, and a modulus-97 remainder of zero.

[![Checks](https://github.com/bde-labs/fr-rib-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/fr-rib-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/fr-rib-check fr-rib-check samples/clean.txt
```

Or install with pipx:

```sh
pipx install git+https://github.com/bde-labs/fr-rib-check
```

From a checkout, run:

```sh
python3 -B -m fr_rib_check samples/clean.txt
```

Output:

```text
fr-rib-check 20041010050500013M02606
```

`samples/traditional.txt` is the same RIB with the branch leading zero dropped. `samples/bad-check.txt` is the electronic example with the key changed from 06 to 07:

```text
error bad-check
```

Use `-` to read stdin. `-h` or `--help` prints help and exits 0. Exit 0 is a pass or that help. Exit 1 means the file was rejected. Exit 2 means the arguments are wrong.

## What it checks

The domestic number is the RIB from ECBS TR 201, version 3.23, February 2007, France chapter. Bank code 5 digits, branch code 5 digits, account 11 characters, key 2 digits. Spaces, ASCII dots, and ASCII dashes are separators. A run of separators is one break. Short fields grow on the left with zeros. Letters use the nine published columns: A and J are 1; B, K, and S are 2; C, L, and T are 3; D, M, and U are 4; E, N, and V are 5; F, O, and W are 6; G, P, and X are 7; H, Q, and Y are 8; I, R, and Z are 9. The tool converts those letters, divides the 23-digit value by 97, and passes only when the remainder is 0. When separators are present, a bad shape is reported before a field-width check.

| Code | When |
| --- | --- |
| bad-char | a byte outside digits, A-Z, space, `.`, and `-` |
| bad-length | compact form is not 23 characters, the file is empty, or a four-field form has a field wider than 5, 5, 11, or 2 |
| bad-shape | separators are present but there are not four fields, or a separator is first or last |
| bad-bank | the bank field is not all digits |
| bad-branch | the branch field is not all digits |
| bad-key | the key field is not all digits |
| bad-check | the 23-digit value leaves a remainder other than 0 |
| too-large | the file is longer than 64 raw bytes |
| unreadable | the path cannot be read |

## Scope and non-goals

The tool judges one saved RIB. It does not look up a bank, build an IBAN, accept an IBAN, or accept the account field by itself. It does not treat the key as a range from 01 to 97. Lowercase letters are rejected. The letter table is not the IBAN table, where A is 10 and Z is 35.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
