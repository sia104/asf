# Benchmark spec: unit converter web page

Goal: a single-page web app that converts lengths between metres, feet and inches.
Run it with `asf-build` for real-agent evaluation (AC1). Its holdouts drive the page
in a browser through Playwright.

## Requirements

- REQ-1: The app shall serve the page at `/` from a command documented in the README.
- REQ-2: When the user types a number and picks "from" and "to" units, the page shall show the converted value, rounded to 4 decimal places, without reloading.
- REQ-3: If the input is not a number, then the page shall show "Enter a number" and no result.
- REQ-4: The page shall be usable by keyboard alone, and every control shall have a label.
- REQ-5: While the viewport is 375 px wide, the page shall show every control without horizontal scrolling.
