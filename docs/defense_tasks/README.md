# FYP Defense Tasks — Complete Copy-Paste Folders

Each folder below is **self-contained** with a `README.md` and **full, ready-to-copy code files** split into `backend/` (FastAPI + SQLite) and `android/` (Kotlin + Jetpack Compose + Retrofit).

## Full-Stack Tasks (Database + Backend API + Android UI)
| Folder | What it does |
|---|---|
| `01_notes_crud_fullstack/` | New `user_notes` table + full Create / Read / Update / Delete backend & Android screen |
| `02_dashboard_real_count/` | Full `DashboardScreen.kt` replacing hardcoded `"1,284"` with real DB count |
| `03_top_users_leaderboard/` | Wire existing `TopUsersScreen` (`GET /users/top`) to Dashboard |
| `04_history_rating_fullstack/` | Add 1–5 star `rating` column to `analysis_history` + endpoint + `RatingRow.kt` |
| `05_delete_history_fullstack/` | `DELETE /analyze/history/{id}` + confirmation dialog `DeleteHistoryDialog.kt` |
| `06_search_history_db_fullstack/` | DB `LIKE` search endpoint + full `HistorySearchScreen.kt` |
| `07_signup_roll_number_fullstack/` | Add `roll_number` field to `users` table + full schemas + signup snippet |
| `08_share_from_history/` | Reuse `ShareCodeDialog` to share any saved history item to another user |
| `09_share_likes_fullstack/` | New `share_likes` table + toggle endpoint + `ShareLikeButton.kt` |
| `15_edit_profile_name_fullstack/` | Edit logged-in user display name (`PUT /auth/profile` + `EditProfileDialog.kt`) |
| `16_share_comments_fullstack/` | Comments/replies on shared code (`share_comments` table + `ShareCommentsScreen.kt`) |
| `17_history_tags_filter_fullstack/` | Add `tag` column to `analysis_history` + filter by tag endpoint + `TagChipPicker.kt` |
| `18_quiz_deadline_fullstack/` | Add `due_date` column to `quizzes` + open/closed endpoint + `QuizDeadlineBadge.kt` |
| `20_dashboard_real_stats_cards_fullstack/` | 4 live DB stat cards (`GET /stats/summary` + `StatsSummaryGrid.kt`) |
| `21_admin_users_list_fullstack/` | All registered users directory (`GET /admin/users` + `UsersDirectoryScreen.kt`) |

## Frontend-Only Tasks (Android Jetpack Compose)
| Folder | What it does |
|---|---|
| `10_frontend_search_and_filters/` | Reusable `SearchAndFilterBar.kt` (live search + filter chips) |
| `11_frontend_copy_and_share/` | Reusable `CopyShareActions.kt` (clipboard + Android share sheet) |
| `12_frontend_bottom_nav_tab/` | Full `AppBottomNavigation.kt` with a `Shared` tab added |
| `13_frontend_local_settings_toggle/` | Reusable `LocalPreferenceToggle.kt` persisted with `SharedPreferences` |
| `14_frontend_offline_sqlite_favorites/` | Reusable `FavoriteToggleButton.kt` backed by local `FavoritesDbHelper` |
| `19_export_code_file_android/` | Save documented/optimized code as a `.cpp` file (`CreateDocument`) |
| `22_frontend_dark_mode_and_font_size/` | Live code font size slider + dark mode toggle (`SharedPreferences`) |

## Database & SQL Tasks (Beginner-Friendly, Runnable on `app.db`)
| Folder | What it does |
|---|---|
| `23_db_top_students_optimize_analyze/` | Top students by analyze, optimize, and total (SQL + Python + FastAPI) |
| `24_db_user_activity_joins/` | `JOIN` + `GROUP BY` queries for top senders, receivers, and share updates |
| `25_db_quiz_scores_and_pass_rate/` | Quiz summary, passed/failed counts, and students who haven't submitted |
| `26_db_daily_and_recent_activity/` | Analyses per day, last 7 days filter, and recently joined users |
| `27_db_crud_and_safe_alter/` | The 5 core SQL commands (`SELECT/INSERT/UPDATE/DELETE/ALTER`) + `inspect_db.py` |
| `28_db_common_sql_patterns_cheat/` | Plain-English SQL translator ("If supervisor says X → run this") |

## Senior Supervisor Deep-Understanding Tasks (Architecture, AST, Security & Viva Q&A)
| Folder | What it tests |
|---|---|
| `29_supervisor_new_ast_quiz_rule/` | Add `for_loop` & `no_recursion` deterministic Tree-sitter AST rules to `quiz_rule_checker.py` |
| `30_supervisor_change_password_auth/` | Secure `POST /auth/change-password` (PBKDF2 salt+hash + session invalidation) + Android dialog |
| `31_supervisor_unread_badge_dashboard/` | Live unread badge reusing existing `GET /shares/stats` (no new endpoint) |
| `32_supervisor_security_validation_audit/` | IDOR / ownership / input validation audit with runnable `TestClient` checks |
| `33_supervisor_db_audit_log_fullstack/` | Relational `activity_logs` audit table + helper + Android timeline screen |
| `34_supervisor_optimization_speedup_report/` | Verified vs unverified optimization speedup report (SQL + API + Compose card) |
| `35_role_based_teacher_student_fullstack/` | Role-Based Access Control (`teacher` vs `student`): DB column, `require_role()` 403 guard, Android role selector & separate dashboard panels |

Also see `../FYP_DEFENSE_CHEATSHEET.md` for offline `curl` commands, SQLite inspection one-liners, and common error fixes.
