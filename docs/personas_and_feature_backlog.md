# CineSense Personas and Initial Feature Backlog

## Purpose and scope

CineSense helps people discover movies by comparing a film they like with other films' genres, keywords, cast, director, and plot descriptions. This plan connects five intended user types to an initial product backlog. The first release should provide a reliable, understandable recommendation flow over a larger movie catalog, while keeping the included sample usable for demonstrations.

The personas below are fictional planning personas based on the intended audiences in the project proposal. They are hypotheses to validate with users, not findings from interviews or surveys. Priorities and dependencies are proposed for team review; they do not assign teammates or commit the team to a sprint.

## Current project baseline

The supplied proof of concept contains a hand-written, 30-movie CSV. `poc_recommender.py` combines metadata, builds TF-IDF vectors, and ranks movies with cosine similarity. It excludes the selected movie and returns five results by default. `app.py` provides a Streamlit title selector and displays each result's title, year, genres, and similarity score.

The current code rebuilds the vectors on each recommendation request. It matches by title and uses the first matching row; it does not use stable movie identifiers. Overviews influence the ranking but are not displayed. No explicit genre/year filters, explanations of individual matches, or application-level error recovery are implemented. These observations come from source inspection, not an execution test.

The proposal plans a TMDB 5000-derived catalog, subject to reviewing data terms and attribution. This backlog retains the existing Python, pandas, scikit-learn, and Streamlit approach. Accounts, private viewing histories, collaborative filtering, payments, and streaming availability are outside this initial release.

## Five user personas

### P1 Maya Chen: the busy casual viewer

- **Context:** Maya is a 21-year-old college student who watches movies after class. She knows a few favorites but does not want to browse a long catalog before choosing something.
- **Goal:** Select one familiar movie and quickly get a manageable set of alternatives.
- **Frustrations:** Long lists, unclear title matches, and recommendations that provide too little information to make a choice.
- **Needs:** Searchable movie selection, five ranked results, short overviews, and a clear way to recover from an empty result.
- **Scenario:** Maya selects *The Matrix*, compares the five suggestions, reads a synopsis, and chooses a film without opening several other pages.
- **Success criterion:** In a usability check, Maya can select the intended movie and identify a candidate from its displayed details without assistance.
- **Related features:** Select movies and filter recommendations; Return reliable ranked recommendations; Show movie details and explain recommendations; Provide an accessible interface with clear error recovery.

### P2 Jordan Ellis: the genre explorer

- **Context:** Jordan is a 28-year-old regular movie viewer who wants to move beyond familiar titles while staying within a preferred genre or release period.
- **Goal:** Find similar films that fit the kind of movie Jordan wants to watch tonight.
- **Frustrations:** Repeated suggestions from a small catalog and results outside the desired genre or decade.
- **Needs:** A larger catalog, genre and release-year filters, and clear feedback when a filter is too restrictive.
- **Scenario:** Jordan chooses *Arrival*, restricts results to science fiction from a selected year range, then widens the range if too few matches remain.
- **Success criterion:** Every returned movie satisfies the active filters; Jordan can reset those filters without losing the selected seed movie.
- **Related features:** Import and validate the larger movie catalog; Select movies and filter recommendations; Return reliable ranked recommendations; Provide an accessible interface with clear error recovery.

### P3 Elena Rivera: the film enthusiast

- **Context:** Elena is a 35-year-old film-club participant who notices directors, actors, themes, and storytelling styles when choosing films.
- **Goal:** Understand why a suggested movie relates to a favorite and decide whether that connection is interesting.
- **Frustrations:** Opaque rankings and numerical scores that do not explain the relationship between two films.
- **Needs:** Visible movie metadata, evidence of shared attributes, and an explanation of what similarity scores mean.
- **Scenario:** Elena selects *The Prestige* and examines whether a result shares its director, cast, genre, or keywords before discussing the suggestion with her club.
- **Success criterion:** Elena can identify at least one displayed, verifiable connection for a recommendation, or understand when no simple shared attribute explains it.
- **Related features:** Import and validate the larger movie catalog; Show movie details and explain recommendations.

### P4 Sam Patel: the student learning recommendation systems

- **Context:** Sam is a 20-year-old computing student learning how text features become recommendations. Sam can read Python but is new to machine learning.
- **Goal:** Connect the visible output to the metadata, TF-IDF representation, and cosine-similarity calculation.
- **Frustrations:** Demonstrations that show scores without explaining their inputs or implying that similarity predicts personal enjoyment.
- **Needs:** An accessible method explanation, a repeatable sample demonstration, and examples of how shared metadata relates to a result.
- **Scenario:** Sam selects a sample movie, inspects its suggestions, and uses the method panel to explain the pipeline to a classmate.
- **Success criterion:** Sam can describe the input fields and ranking steps and distinguish metadata similarity from a movie rating or probability of enjoyment.
- **Related features:** Return reliable ranked recommendations; Show movie details and explain recommendations.

### P5 Avery Brooks: the portfolio reviewer

- **Context:** Avery is a 32-year-old technical recruiter or project evaluator who has limited time to assess a student demonstration and often navigates with a keyboard.
- **Goal:** See a coherent end-to-end application and understand its capabilities and limitations.
- **Frustrations:** Slow repeated interactions, crashes, inaccessible controls, and unclear distinctions between sample data and the planned full catalog.
- **Needs:** Reliable loading, responsive repeated requests, readable results, keyboard access, and clear dataset and method information.
- **Scenario:** Avery opens the demo, selects two different movies, inspects the ranking explanation, and checks the active catalog information.
- **Success criterion:** Avery completes the selection-to-results flow by keyboard and sees a clear explanation or recovery message instead of an unhandled error.
- **Related features:** Import and validate the larger movie catalog; Return reliable ranked recommendations; Show movie details and explain recommendations; Provide an accessible interface with clear error recovery.

## Initial feature list

The backlog contains exactly five features. Related work is grouped into each feature's acceptance criteria: selection includes filtering, ranking includes caching, details include explanations, and interface quality includes accessibility and error recovery. All five are proposed first-release requirements, not a commitment to implement them for the planning submission. Owners and estimates remain for team planning.

| Feature | Priority | Current coverage | Personas |
| --- | --- | --- | --- |
| Import and validate the larger movie catalog | Must | Sample CSV only | P2, P3, P5 |
| Select movies and filter recommendations | Must | Basic title selector; no explicit genre/year filters | P1, P2 |
| Return reliable ranked recommendations | Must | Core ranking exists; vectors recomputed per request | P1, P2, P4, P5 |
| Show movie details and explain recommendations | Must | Title, year, genres, and score only; method described in proposal/README | P1, P3, P4, P5 |
| Provide an accessible interface with clear error recovery | Must | Streamlit widgets; accessibility not audited; limited error handling | P1, P2, P5 |

## Scrum card specifications

Create one draft card per section below, using its heading as the title and its story, priority, dependencies, and acceptance criteria as the description. Keep these five cards in Backlog until the team schedules them. Check for existing cards before adding duplicates. A feature is complete only after its acceptance criteria are verified.

The catalog schema enables stable-ID selection and ranking. Selection and ranking can then be integrated with filtering. Movie details build on ranked results; accessibility and recovery checks cover the completed flow.

### Import and validate the larger movie catalog

**User story:** As Jordan, I want a wider catalog so that suggestions extend beyond the demonstration sample.

**Priority:** Must  
**Dependencies:** None

**Acceptance criteria**

- [ ] Import movie and credit records by movie ID into a consistent schema containing ID, title, year, genres, keywords, cast, director, and overview.
- [ ] Reject records without usable IDs or titles, handle duplicate IDs deterministically, and tolerate missing optional metadata.
- [ ] Record the data source, version or download date, and attribution/redistribution requirements before distributing the larger dataset.
- [ ] Keep the sample catalog usable without an API key or download, and display the active dataset and usable movie count.

### Select movies and filter recommendations

**User story:** As Maya and Jordan, I want to select the intended movie and narrow suggestions by genre and year so that results match my preferences.

**Priority:** Must  
**Dependencies:** Import and validate the larger movie catalog; filtered results integrate with Return reliable ranked recommendations

**Acceptance criteria**

- [ ] Provide searchable selection with title and year; use stable IDs and an additional identifier when titles and years are identical.
- [ ] Verify that two records with the same title can be selected independently; a missing selection must not trigger an unintended recommendation.
- [ ] Apply optional genre and inclusive year filters before choosing the top five candidates, while retaining the same catalog similarity model.
- [ ] Label multiple genres as matching any selected genre, exclude unknown years when year filtering is active, and prevent or explain invalid year ranges.
- [ ] Let users reset filters without losing their selected movie, and explain when filters leave no matching candidates.

### Return reliable ranked recommendations

**User story:** As Maya and Avery, I want a short, consistent list that responds promptly so that I can explore similar movies easily.

**Priority:** Must  
**Dependencies:** Import and validate the larger movie catalog; stable-ID selection from Select movies and filter recommendations

**Acceptance criteria**

- [ ] Use TF-IDF and cosine similarity to return up to five distinct eligible movies, excluding the selected ID and zero-similarity candidates.
- [ ] Order by unrounded similarity with a deterministic tie-breaker; show finite scores and explain when fewer than five matches are available.
- [ ] Verify normal selections, tied scores, small catalogs, and seeds with no positive matches.
- [ ] Reuse catalog processing and fitted vectors across selections; invalidate caches when the dataset or preprocessing configuration changes.
- [ ] Verify cached and fresh rankings agree, confirm repeated requests do not refit the vectorizer, and record initial-load and median repeated-request timings with machine and catalog details.

### Show movie details and explain recommendations

**User story:** As Elena and Sam, I want useful movie details and understandable explanations so that I can judge suggestions and learn how the system works.

**Priority:** Must  
**Dependencies:** Return reliable ranked recommendations

**Acceptance criteria**

- [ ] Display title, year, genres, synopsis, and similarity score, with cast and director available in expandable details and readable fallbacks for missing values.
- [ ] Show verified shared genres, keywords, cast, or director values when available; label these as shared attributes rather than a complete score breakdown.
- [ ] When no simple shared attribute is available, describe the match as overall text similarity without inventing a reason.
- [ ] Explain metadata inputs, TF-IDF, cosine similarity, the active dataset and required attribution, and limitations of catalog coverage and metadata quality.
- [ ] State that the system does not use private viewing history and that similarity is not a rating, confidence level, or guarantee of enjoyment.

### Provide an accessible interface with clear error recovery

**User story:** As Maya and Avery, I want a readable interface with keyboard access and helpful recovery messages so that I can complete the recommendation flow reliably.

**Priority:** Must  
**Dependencies:** The catalog, selection, ranking, and movie-detail features

**Acceptance criteria**

- [ ] Show readable recovery messages for missing or unreadable data, invalid schema, an empty catalog, and data with no usable text features instead of unhandled tracebacks.
- [ ] Distinguish missing selections, unknown movie IDs, and no eligible results, with relevant actions such as choosing another movie or resetting filters.
- [ ] Do not display stale results as belonging to a failed new request; keep diagnostic details out of the main user-facing message.
- [ ] Verify keyboard selection, filtering, and detail expansion with visible focus and no keyboard traps.
- [ ] Use meaningful input labels and result headings, communicate errors and scores through text, and verify readability at 200% zoom plus a screen-reader spot check.
