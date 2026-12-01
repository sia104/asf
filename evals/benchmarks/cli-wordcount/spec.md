# Word count CLI

Goal: a small command-line tool that counts the words in a text.

## Requirements

- REQ-1: When given the path of a UTF-8 text file, the CLI shall print the number of whitespace-separated words in it, followed by a newline.
- REQ-2: When no path is given, the CLI shall count the words read from standard input.
- REQ-3: If the file does not exist, then the CLI shall print an error to standard error and exit with status 2.

## Out of scope

Byte, line and character counts.
