# Seven-minute demonstration

Use the [local setup](../README.md) with development data and mock mode. Keep two browser sessions open. In the second, sign in as `daniyar@example.com` with the local demo password from the README and open `/courses/modern-frontend`. Have a fresh registration email, an unused course ID and `api/seed/sample.mp4` ready.

| Time | Action | What the audience sees |
|---|---|---|
| 0:00 | Browse the unfiltered catalog, switch pages, sort by title, filter by level, then select intermediate | Results change without a reload. Cards include the lesson count and duration |
| 0:40 | Open the React course and like it as a guest | The login page keeps the course as the return destination |
| 1:00 | Register with a name, the existing address `asel@example.com` and a password of at least 15 characters. Correct the email and re-enter the password | The email field displays the conflict. Registration with a fresh address returns to the course |
| 1:40 | Enroll and like the course | Both windows update the counters without a reload |
| 2:20 | Open the first lesson and seek to 00:02 | The player continues from the selected position. A valid byte range returns HTTP 206 |
| 2:50 | Mark the lesson complete, return to the course and open My Courses | One of three lessons is complete. The progress bar shows 33% and Continue links to the next lesson |
| 3:30 | Sign out and log in as the local administrator. Create a course, then reuse its ID | The course appears and a duplicate ID triggers an inline error |
| 4:20 | Add a five-second lesson, upload sample.mp4, then try an invalid replacement | The uploaded lesson becomes visible and a rejected replacement leaves the valid video intact |
| 5:00 | In the second window, search for `постгрес`, `контейнеризация`, and `стилизация` | The normalized mock terms retrieve the PostgreSQL, Docker and CSS courses respectively |
| 5:30 | Ask about Docker. Then ask `Звездоплавание ксенобиология гравитоны антиматерия` | The first response links to a source. The second returns “There are no suitable courses in the catalog” and no sources |
| 6:00 | Request Python recommendations | Suggestions exclude courses already taken by the student |
| 6:20 | Save a favorite, inspect similar courses and open /sitemap.xml | The saved item is personal, the current course is excluded from suggestions and the sitemap lists courses |
| 6:50 | Switch to the architecture diagram | Explain the session boundary, video streaming and cross-window updates |

Diyar presents the UI, Ilya explains video and AI, Akram covers data integrity, and Damir covers deployment and checks. If the provider is unavailable, demonstrate mock mode. If the stack fails, use the [four screenshots](demo) and a completed test run. After a WebSocket outage, demonstrate the reconnect state and REST refresh.
