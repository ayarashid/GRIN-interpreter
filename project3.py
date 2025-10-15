# project3.py
#
# ICS 33 Spring 2025
# Project 3: Why Not Smile?
#
# The main module that executes your Grin interpreter.
#
# WHAT YOU NEED TO DO: You'll need to implement the outermost shell of your
# program here, but consider how you can keep this part as simple as possible,
# offloading as much of the complexity as you can into additional modules in
# the 'grin' package, isolated in a way that allows you to unit test them.

import grin
import sys
import re


class Token:
    def __init__(self, token_type, value):
        self.type = token_type
        self.value = value

    def __repr__(self):
        return f"Token({self.type}, {self.value})"

# testing token file

class Lexer:
    TOKEN_PATTERNS = [
        (r'\bLET\b', 'LET'), (r'\bPRINT\b', 'PRINT'), (r'\bINNUM\b', 'INNUM'),
        (r'\bINSTR\b', 'INSTR'), (r'\bADD\b', 'ADD'), (r'\bSUB\b', 'SUB'),
        (r'\bMULT\b', 'MULT'), (r'\bDIV\b', 'DIV'), (r'\bGOTO\b', 'GOTO'),
        (r'\bGOSUB\b', 'GOSUB'), (r'\bRETURN\b', 'RETURN'), (r'\bEND\b', 'END'),
        (r'\bIF\b', 'IF'),
        (r'<>', 'NOT_EQUAL'), (r'<=', 'LESS_EQUAL'), (r'>=', 'GREATER_EQUAL'),
        (r'<', 'LESS'), (r'>', 'GREATER'), (r'=', 'EQUAL'),
        (r'[A-Za-z_][A-Za-z0-9_]*:', 'LABEL'),
        (r'[A-Za-z_][A-Za-z0-9_]*', 'IDENTIFIER'),
        (r'[-+]?\d+\.\d+', 'FLOAT'), (r'[-+]?\d+', 'INTEGER'),
        (r'"[^"]*"', 'STRING')
    ]

    def __init__(self, lines):
        self.lines = lines

    def tokenize(self):
        tokens = []
        for line in self.lines:
            line_tokens = []
            while line:
                line = line.lstrip()
                matched = False
                for pattern, token_type in self.TOKEN_PATTERNS:
                    match = re.match(pattern, line)
                    if match:
                        line_tokens.append(Token(token_type, match.group(0)))
                        line = line[len(match.group(0)):]
                        matched = True
                        break
                if not matched:
                    raise ValueError(f"Invalid syntax: {line}")
            tokens.append(line_tokens)
        return tokens
#testing block

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.labels = {}


    def parse(self):
        statements = []
        for idx, line in enumerate(self.tokens):
            if not line:
                statements.append((None, []))
                continue
            if line[0].type == 'LABEL':
                label = line.pop(0).value[:-1]
                self.labels[label] = len(statements)
            if not line:
                statements.append((None, []))
                continue
            command = line[0].type
            args = [t.value for t in line[1:]]
            statements.append((command, args))
        return statements, self.labels
# testing block


class ProgramState:
    def __init__(self):
        self.variables = {}  # dict
        self.call_stack = []  # list

    def set_variable(self, name, value):
        self.variables[name] = value

    def get_variable(self, name):
        return self.variables.get(name, 0) #retrieves the value of a variable


class Interpreter:
    def __init__(self, statements, labels, state):
        self.statements = statements
        self.labels = labels
        self.state = state
        self.current_line = 0

    def resolve_target(self, target):
        if target in self.state.variables:
            return int(self.state.get_variable(target))
        if target in self.labels:
            return self.labels[target]
        return int(target)

    def evaluate_condition(self, x, op, y):
        x_val = self.state.get_variable(x) if x in self.state.variables else self._convert(x)
        y_val = self.state.get_variable(y) if y in self.state.variables else self._convert(y)
        return {
            '=': x_val == y_val,
            '<>': x_val != y_val,
            '<': x_val < y_val,
            '<=': x_val <= y_val,
            '>': x_val > y_val,
            '>=': x_val >= y_val
        }[op]


    def _convert(self, val):
        if val.startswith('"') and val.endswith('"'):
            return val.strip('"')
        try:
            return int(val)
        except ValueError:
            return float(val)
    def execute(self):
        # Run until we reach the end of the statements
        while self.current_line < len(self.statements):
            statement, args = self.statements[self.current_line]

            # Skip empty lines
            if statement is None:
                self.current_line += 1
                continue

            # Handle variable assignment
            if statement == "LET":
                var_name, value = args[0], args[1]
                if value in self.state.variables:
                    value = self.state.get_variable(value)
                else:
                    value = self._convert(value)
                self.state.set_variable(var_name, value)

            # Output variable value
            elif statement == "PRINT":
                print(self.state.get_variable(args[0]))

            # Read number input (integer or float)
            elif statement == "INNUM":
                val = input()
                try:
                    val = int(val)
                except ValueError:
                    val = float(val)
                self.state.set_variable(args[0], val)

            # Read string input
            elif statement == "INSTR":
                self.state.set_variable(args[0], input())

            # Handle arithmetic operations: ADD, SUB, MULT, DIV
            elif statement in {"ADD", "SUB", "MULT", "DIV"}:
                var_name, value = args[0], args[1]
                current = self.state.get_variable(var_name)
                if value in self.state.variables:
                    value = self.state.get_variable(value)
                else:
                    value = self._convert(value)

                if statement == "ADD":
                    result = current + value
                elif statement == "SUB":
                    result = current - value
                elif statement == "MULT":
                    result = current * value
                elif statement == "DIV":
                    if value == 0:
                        raise ValueError("Division by zero")
                    # Integer division if both are ints, else float division
                    result = current // value if isinstance(current, int) and isinstance(value, int) else current / value

                self.state.set_variable(var_name, result)

            # Unconditional or conditional jump to another line
            elif statement == "GOTO":
                if "IF" in args:
                    idx = args.index("IF")
                    target = args[0]
                    x, op, y = args[idx + 1:idx + 4]
                    if self.evaluate_condition(x, op, y):
                        self.current_line = self.resolve_target(target)
                        continue
                else:
                    self.current_line = self.resolve_target(args[0])
                    continue

            # Subroutine jump: save return address and jump
            elif statement == "GOSUB":
                self.state.call_stack.append(self.current_line + 1)
                self.current_line = self.resolve_target(args[0])
                continue

            # Return from a GOSUB call
            elif statement == "RETURN":
                if not self.state.call_stack:
                    raise ValueError("RETURN without GOSUB")
                self.current_line = self.state.call_stack.pop()
                continue

            # End the program
            elif statement == "END":
                break

            # Move to the next line
            self.current_line += 1


def main() -> None:
    lines = []

    # Read lines from standard input until a line with just a dot (.) is entered
    for line in sys.stdin:
        stripped_line = line.strip()
        if stripped_line == ".":
            break
        lines.append(stripped_line)

    try: # Create a Lexer to convert lines of code into tokens
        lexer = Lexer(lines)
        tokens = lexer.tokenize()
        # Parse the tokens into statements and label mappings
        parser = Parser(tokens)
        parsed_statements, labels = parser.parse()
        # Set up the initial program state
        state = ProgramState()
        # Create an Interpreter with the parsed program and state
        interpreter = Interpreter(parsed_statements, labels, state)
        # Run the Grin program
        interpreter.execute()

    # Catch and display any errors that occur during processing
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    main()
