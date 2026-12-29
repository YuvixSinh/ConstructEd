# Curriculum catalogue

The catalogue contains topic and level entries for maths, biology, chemistry, physics, computing, English, history, geography, business, economics, psychology, sociology, religious studies, French, Spanish and German. Science searches combine the three sciences. The topic picker searches names and aliases within the selected subject and level.

Business, economics, psychology and sociology at foundation level are introductory
preparation topics. They draw on related KS3 citizenship or science content and
do not imply that England requires these as separate KS3 subjects. Religious
education follows local arrangements, so its foundation reference is guidance.
The GCSE and A-level entries are broad application summaries and need review
against the learner's chosen specification.

## Sources

The catalogue is an application index of concepts informed by the Department for Education's published frameworks.

- [National curriculum programmes of study](https://www.gov.uk/government/collections/national-curriculum) for KS3
- [GCSE subject content](https://www.gov.uk/government/collections/gcse-subject-content) for GCSE
- [AS and A-level subject content](https://www.gov.uk/government/collections/gce-as-and-a-level-subject-content) for A-level

Each catalogue entry includes its source publication. Topic labels, aliases and short objectives are application summaries. History periods and literary texts vary between schools and exam boards. The catalogue provides common study topics and does not claim to cover every optional specification or set text.

## Maintenance

The original scoped entries live in `app/data/curriculum.psv`. Additional level-specific topics live in `app/data/catalogue_topics.psv`. Use F for KS3, S for GCSE and C for A-level. Separate aliases with `~` and concepts with semicolons. The SQLite catalogue is rebuilt when either seed changes.

Topic and alias tokens are indexed by subject and level for incremental search. Opening a subject and level in the notes browser loads its catalogue once. Saved custom topics are included alongside catalogue topics.

Learners can still enter an unlisted topic. Gemini scopes it for the selected level when a catalogue match is unavailable.
