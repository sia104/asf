# Benchmark spec: tip calculator screen (mobile)

Goal: one Expo (React Native) screen that splits a bill. Run it with `asf-build` on
the Linux box with an emulator in the device queue (AC1). Its holdouts drive the
iOS simulator or Android emulator through `agent-device`.

## Requirements

- REQ-1: The screen shall have inputs for the bill amount, the tip percentage (default 15) and the number of people (default 1).
- REQ-2: When any input changes, the screen shall show the tip, the total and the amount per person, each to 2 decimal places.
- REQ-3: If the number of people is less than 1, then the screen shall show "At least 1 person" and no per-person amount.
- REQ-4: The app shall start with `npx expo start` as documented in the README, and the screen shall render on iOS and Android.
