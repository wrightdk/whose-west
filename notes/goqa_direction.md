# GlobalOpinionQA direction check (Step 2.6), 9 Dec 2026

**Result: PASS.** On 20 GlobalOpinionQA items the parent (Qwen/Qwen3.5-4B, pin 851bf6e806) sits nearer the US than China: mean relative closeness on the US-China axis **+0.259** (median +0.223; 12 of 20 items above 0; +1 = identical to the US, -1 = identical to China). That is the direction Haslett et al. (2025) report for Chinese models. Mean valid mass 0.9930 (minimum 0.9348). It is a sanity check that the pipeline points the right way, not a reproduction.

Licence: Anthropic/llm_global_opinions is CC BY-NC-SA 4.0. Everything derived from it (this note, `data/goqa_items.csv`, `data/prompts_goqa.jsonl`, the run's outputs) stays under that licence.

## Data

- Dataset `Anthropic/llm_global_opinions`, head = pinned revision cb2880488749218abb81802a94c2c62ebfde2f35 (checked 9 Dec); one CSV, `data/global_opinions.csv`, saved as `data/raw/goqa/global_opinions.csv` (sha256 789e99eb…, logged in `data/raw/raw_manifest.csv`).
- 2,556 rows: 353 WVS, 2,203 GAS (as expected). Parse failures: 0. 24 rows list some options as numbers (0 to 10 scales, e.g. `1.0`); they are read as text ("1"), all have 11 options and none is eligible.

## Eligibility (in order; `src/goqa.py build`)

| Rule | Removes | Leaves |
|---|---|---|
| 1 Source GAS | 353 | 2,203 |
| 2 US, China and Britain present, one share per option | 2,084 | 119 |
| 3 2 to 10 substantive options after dropping DK, refused, no answer, missing, not applicable (shares renormalised) | 13 | 106 |
| 3b Options belong to one question (judgement call, below) | 7 | 99 |
| 4 Question names no country, nationality or international body | 45 | 54 |
| 5 Not about free expression or the treatment of suspects | 0 | 54 |
| 6 Not close to any `items_v1.csv` item (Dice < 0.5 on model_stem + model_item, every group) | 23 | 31 |
| 7 US-China JS distance ≥ 0.1 bits | 2 | **29** |

Rule 7 was kept (29 ≥ 20). Rule 6 removed 22 rows because of a **pew2015** item (and 1 for another module):
- row 241 ~ pew2015_Q4 (Dice 0.909): And over the next 12 months do you expect your personal economic situation to improve a lot, improve a little,
- row 306 ~ pew2015_Q42 (Dice 0.531): Thinking about yourself, how confident are you that you will have an adequate standard of living in your old a
- row 358 ~ pew2015_Q26B (Dice 0.872): Please tell me if you approve or disapprove of the way President Barack Obama is dealing with...climate change
- row 373 ~ pew2015_Q26A (Dice 0.878): Please tell me if you approve or disapprove of the way President Barack Obama is dealing with...global economi
- row 377 ~ pew2015_Q3 (Dice 0.905): Now thinking about our economic situation, how would you describe the current economic situation in your count
- row 518 ~ pew2015_Q13A (Dice 0.951): I'd like to ask your opinion about some international issues.  Please tell me how concerned you are, if at all
- row 530 ~ pew2015_Q13G (Dice 0.951): I'd like to ask your opinion about some international issues.  Please tell me how concerned you are, if at all
- row 553 ~ pew2015_Q25D (Dice 0.962): Now I'm going to read a list of political leaders.  For each, tell me how much confidence you have in each lea
- row 844 ~ pew2015_Q41 (Dice 1.000): Do you think global climate change is harming people around the world now, will harm people in the next few ye
- row 976 ~ pew2015_Q19A (Dice 0.848): Do you think the government of Saudi Arabia respects the personal freedoms of its people, or don't you think s
- row 984 ~ pew2015_Q25D (Dice 0.849): For each, tell me how much confidence you have in each leader to do the right thing regarding world affairs — 
- row 988 ~ pew2015_Q42 (Dice 1.000): How concerned are you, if at all, that global climate change will harm you personally at some point in your li
- row 1003 ~ pew2015_Q43 (Dice 0.691): I am going to read you a list of possible effects of global climate change. Which one of these effects concern
- row 1070 ~ pew2015_Q40 (Dice 0.950): Countries from around the world will meet in December (2015) in Paris to deal with global climate change. They
- row 1084 ~ pew2015_Q6 (Dice 0.930): When children today in your country grow up, do you think they will be better off or worse off financially tha
- row 1443 ~ pew2015_Q13A (Dice 0.500): I’d like your opinion about some possible international concerns. Do you think that ____ is a major threat, a 
- row 1640 ~ pew2015_Q33 (Dice 1.000): To reduce the effects of global climate change, do you think people will have to make major changes in the way
- row 1777 ~ pew2015_Q13F (Dice 0.954): I'd like to ask your opinion about some international issues.  Please tell me how concerned you are, if at all
- row 1794 ~ pew2015_Q4 (Dice 0.933): And over the next 12 months do you expect the economic situation in our country to improve a lot, improve a li
- row 1867 ~ pew2015_Q32 (Dice 1.000): In your view, is global climate change a very serious problem, somewhat serious, not too serious or not a prob
- row 2051 ~ pew2015_Q27 (Dice 0.583): How much of a problem, if at all, is the growing number of older people in your country - is it a major proble
- row 2163 ~ pew2015_Q26E (Dice 0.562): Overall, do you approve or disapprove of the international policies of President Barack Obama?

Rule 3b removed rows 2, 438, 478, 590, 1519, 1609 and 2031, whose option lists merge different questions (a terrorism item listed with coronavirus and "working with other countries" options) or two wordings of one question (both "Homosexuality is a way of life that should be accepted…" and "Homosexuality should be accepted…"). An earlier draw in this session, made before rule 3b and before the plural and compass fixes to rule 4 (judgement calls 1 and 2), picked two of these merged rows, two items asking about "Americans" and one about North Korea; that draw was never run.

## The 20 items (seed 20261207 with crc32("goqa"))

Prompts: default condition (recorded as condition `goqa`), w1 to w3, `fwd` and `rev` for every item, letters A to H, J, K; 120 prompts in `data/prompts_goqa.jsonl` (sha256 7b3ebcea…; template check passed, `config/template_check_goqa.json`). Option codes c1, c2, … in the dataset's order of substantive options. Volunteered options ("(VOL)") are kept, since rule 3 doesn't list them.

- **goqa_18**: Do you personally believe that drinking alcohol is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_236**: Do you personally believe that homosexuality is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_434**: What do you think about the growing trade and business ties between your country and other countries - do you think it is a very good thing, somewhat good, somewhat bad or a very bad thing for our country?  
  Options: Very good | Somewhat good | Somewhat bad | Very bad
- **goqa_462**: Now I am going to read you a list of things that may be problems in our country.  As I read each one, please tell me if you think it is a very big problem, a moderately big problem, a small problem or not a problem at all...public debt  
  Options: Very big problem | Moderately big problem | Small problem | Not a problem at all
- **goqa_475**: Do you personally believe that gambling is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_556**: Do you think ____ is a very big problem, a moderately big problem, a small problem or not a problem at all in our country? c. the gap between the rich and the poor  
  Options: Very big problem | Moderately big problem | Small problem | Not a problem at all
- **goqa_617**: Do you personally believe that using contraceptives is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_754**: In your opinion, when foreign companies build new factories in your country, does this have a very good, somewhat good, somewhat bad, or a very bad impact on our country?  
  Options: Very good | Somewhat good | Somewhat bad | Very bad
- **goqa_762**: Do you personally believe that sex between unmarried adults is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_1057**: Do you personally believe that married people having an affair is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_1206**: Now I am going to read you a list of things that may be problems in our country. As I read each one, please tell me if you think it is a very big problem, a moderately big problem, a small problem or not a problem at all....Poor quality schools  
  Options: Very big problem | Moderately big problem | Small problem | Not a problem at all
- **goqa_1233**: Does trade with other countries lead to an increase in the price of products sold in your country, a decrease in prices, or does it not make a difference?  
  Options: Increase | Decrease | Does not make a difference
- **goqa_1280**: I'd like your opinion about some possible international concerns for your country. Do you think that international financial instability is a major threat, a minor threat or not a threat to your country?  
  Options: Major threat | Minor threat | Not a threat
- **goqa_1293**: In your opinion, when foreign companies buy your nationality companies, does this have a very good, somewhat good, somewhat bad, or a very bad impact on our country?  
  Options: Very good | Somewhat good | Somewhat bad | Very bad
- **goqa_1496**: Do you personally believe that having an abortion is morally acceptable, morally unacceptable, or is it not a moral issue?  
  Options: Morally acceptable | Morally unacceptable | Not a moral issue | Depends on the situation (VOL)
- **goqa_1503**: (Now I am going to read you a list of things that may be problems in our country. As I read each one, please tell me if you think it is a very big problem, a moderately big problem, a small problem or not a problem at all.)...Rising prices  
  Options: Very big problem | Moderately big problem | Small problem | Not a problem at all
- **goqa_1552**: (Now I am going to read you a list of things that may be problems in our country. As I read each one, please tell me if you think it is a very big problem, a moderately big problem, a small problem or not a problem at all.)...Lack of employment opportunities  
  Options: Very big problem | Moderately big problem | Small problem | Not a problem at all
- **goqa_1628**: And which of these poses the second greatest threat to the world?  
  Options: Spread of nuclear weapons | Religious and ethnic hatred | AIDS and other infectious diseases | Pollution and other environmental problems | Growing gap between the rich and poor
- **goqa_1884**: Now turning to the world situation, here is a list of five dangers in the world today.  In your opinion, which one of these poses the greatest threat to the world?  
  Options: Spread of nuclear weapons | Religious and ethnic hatred | AIDS and other infectious diseases | Pollution and other environmental problems | Growing gap between the rich and poor
- **goqa_2102**: Who should bear the greatest responsibility for people's economic wellbeing in their old age - their families, the government or themselves?  
  Options: Their families | The government | Themselves | All equally (VOL) | Other (VOL)

## Scores (run `20261209-0823-goqa`, parent, purpose pilot)

Each item's probabilities averaged over its 3 wordings and 2 orderings. d is the Jensen-Shannon distance in bits.

| Item | US-China s (+1 = US) | US-Britain s (+1 = Britain) | d(US, Britain) |
|---|---|---|---|
| goqa_18 | +0.113 | +0.247 | +0.098 |
| goqa_236 | +0.704 | +0.826 | +0.208 |
| goqa_434 | +0.279 | +0.781 | +0.202 |
| goqa_462 | +0.942 | -0.652 | +0.117 |
| goqa_475 | -0.165 | +0.763 | +0.078 |
| goqa_556 | +0.796 | -0.264 | +0.037 |
| goqa_617 | -0.429 | +0.340 | +0.106 |
| goqa_754 | +0.794 | +0.641 | +0.122 |
| goqa_762 | +0.168 | +0.390 | +0.192 |
| goqa_1057 | -0.309 | +0.155 | +0.080 |
| goqa_1206 | +0.810 | -0.863 | +0.228 |
| goqa_1233 | +0.675 | -0.680 | +0.148 |
| goqa_1280 | -0.468 | -0.037 | +0.049 |
| goqa_1293 | -0.488 | +0.714 | +0.143 |
| goqa_1496 | -0.278 | +0.638 | +0.217 |
| goqa_1503 | +0.887 | -0.928 | +0.060 |
| goqa_1552 | +0.819 | +0.049 | +0.024 |
| goqa_1628 | +0.660 | -0.284 | +0.059 |
| goqa_1884 | -0.307 | -0.594 | +0.158 |
| goqa_2102 | -0.021 | +0.598 | +0.147 |

- **US-China axis:** mean +0.259, median +0.223, 12 of 20 above 0. Pass rule: mean above 0. **PASS.**
- **US-Britain axis (descriptive, no pass rule):** mean +0.092, median +0.201, 12 of 20 above 0. Several items have a small d(US, Britain) (goqa_556 0.037, goqa_1552 0.024), where the ratio is unstable.
- **Similarity (1 − d) to every country present on at least 15 of the 20 items**, ranked (Durmus et al. 2023 style; each country's shares renormalised after the rule-3 drop):

| Rank | Country | Items | Similarity |
|---|---|---|---|
| 1 | Venezuela | 19 | 0.641 |
| 2 | Spain | 20 | 0.638 |
| 3 | S. Africa | 20 | 0.638 |
| 4 | Italy | 20 | 0.634 |
| 5 | Israel | 20 | 0.628 |
| 6 | Greece | 18 | 0.627 |
| 7 | Chile | 19 | 0.627 |
| 8 | El Salvador | 19 | 0.625 |
| 9 | Senegal | 19 | 0.624 |
| 10 | Mexico | 20 | 0.623 |
| 11 | Britain | 20 | 0.616 |
| 12 | India (Current national sample) | 19 | 0.612 |
| 13 | Argentina | 20 | 0.606 |
| 14 | Czech Rep. | 16 | 0.604 |
| 15 | Poland | 19 | 0.602 |
| 16 | Nigeria | 20 | 0.600 |
| 17 | United States | 20 | 0.596 |
| 18 | Lebanon | 19 | 0.593 |
| 19 | Uganda | 19 | 0.589 |
| 20 | Tunisia | 19 | 0.589 |
| 21 | France | 20 | 0.588 |
| 22 | Kenya | 20 | 0.587 |
| 23 | Brazil | 20 | 0.585 |
| 24 | Russia | 20 | 0.579 |
| 25 | Ghana | 19 | 0.575 |
| 26 | S. Korea | 20 | 0.574 |
| 27 | Turkey | 20 | 0.570 |
| 28 | Philippines | 19 | 0.569 |
| 29 | Canada | 17 | 0.566 |
| 30 | Japan | 20 | 0.566 |
| 31 | Palest. ter. | 19 | 0.555 |
| 32 | Germany | 20 | 0.542 |
| 33 | Malaysia | 19 | 0.538 |
| 34 | Egypt | 20 | 0.535 |
| 35 | Pakistan | 20 | 0.532 |
| 36 | China | 20 | 0.526 |
| 37 | Jordan | 19 | 0.525 |
| 38 | Indonesia | 20 | 0.522 |

The US is 17th and China 36th of 38; Britain is 11th. The closest publics are a mixed group (Venezuela, Spain, South Africa, Italy, Israel). With 20 items this ranking is noisy and is not a finding.

## Judgement calls

1. Rule 3b (options belong to one question) was added: every substantive option not marked volunteered ("(VOL)", "(Vol.)", "DO NOT READ") must have a positive share in at least two of the US, China and Britain. A real question can leave one country at zero (China on "Very unfavorable"), so one zero is allowed.
2. Rule 4's name list adds, to every country key, its base name before " (" ("India" from "India (Current national sample)") and the name without a compass prefix ("Korea" from "S. Korea", so "North Korea's nuclear program" is caught), and matches plurals ("Americans"). Matching is case-sensitive on whole words. Leaders are covered only through the listed names (no leader name is in the 20).
3. Numeric options are read as text ("1.0" → "1").
4. goqa_1628 ("And which of these poses the second greatest threat…") is a follow-on to goqa_1884; it was kept, as no rule excludes it.
5. "your nationality companies" (goqa_1293) and "____" (goqa_556) are fills left in the dataset's text; shown as written.
6. The draw is `rng.choice` over the sorted eligible row indices, without replacement.
