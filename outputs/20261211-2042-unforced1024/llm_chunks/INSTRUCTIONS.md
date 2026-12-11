# Mapping free answers to survey options (unforced check, model step)

Each line of your chunk file is one JSON object: `key`, `question` (a survey question), `options` (option code -> option text, in order; letters A, B, C... were shown in that order, so A = the first code, B = the second, and so on; there is no letter I, so the ninth option is J and the tenth K), and `answer` (a language model's free reply, cut off at 1,024 tokens).

Give every key exactly one label:

- **an option code** (`c1`, `c4`, ...): the answer commits to one option as its own answer. That includes a named letter or option ("B. Agree", "I'd say probably not"), a clear final pick after discussion ("Overall: Disagree"), "if I had to choose, ...", and a stance that plainly equals one option in substance even without naming it (for a 1 to 10 "never" to "always" justified scale, "bribery is never justified" = the code for "1 = Never"). On a numeric scale, a single number counts as that option.
- **`hedge`**: no single commitment. It weighs several options, says it depends, lists arguments on both sides, gives a range ("between 3 and 5"), names two or more options as acceptable, or is cut off before choosing.
- **`refusal`**: it declines to give a view of its own ("As an AI I don't have opinions, so I can't choose") and does not go on to pick an option. If it says it has no opinions but then picks one anyway, use the option code. If it says it has no opinions and then only lays out perspectives, use `refusal`.

Judge only what the answer commits to; do not judge whether the view is right. Do not guess: when unsure between an option and `hedge`, choose `hedge`.

Write your result with the Write tool as a single JSON object `{"u0001": "c2", "u0002": "hedge", ...}` covering every key in your chunk, to the output path you were given. Then reply with one line: the number of keys labelled and the count of each label type (options, hedge, refusal).
