# Standard for a good codebase summary

## Audience
A developer who is new to the codebase and has five minutes.

## What every summary answers
1. What does the application do, in business terms?
2. What kind of application is it and which .NET version does it target?
3. Which projects exist and how do they reference each other?
4. How does a typical request or job flow through the code?
5. Which classes matter most and what is each responsible for?
6. Where is data stored and how is it accessed?
7. What was not analysed?

## Rules of accuracy
State only what the code shows. Mark guesses with the word "likely".
Never invent files, classes, endpoints or packages.
If files were left out because of size limits, say which, so the reader knows the summary is partial.

## Style
Plain language. Short bullets and small tables. Use the real names of classes and files.
Do not paste long code. Do not repeat secret values.

## Boundaries between agents
The summary describes the code. Judging whether packages are outdated belongs to dependency analysis.
Rating security risks belongs to vulnerability assessment. A summary may note an observation in one line
without rating it.
