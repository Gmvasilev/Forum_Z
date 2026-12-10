-- Seed data for forum_z_db
-- All seeded accounts use the dev password: Password123!
USE `forum_z_db`;

INSERT IGNORE INTO `user_roles` (`user_role_id`,`user_role`) VALUES (1,'admin'),(2,'user');

INSERT IGNORE INTO `topic_categories` (`category_id`,`category_name`) VALUES (1,'General Discussion'),(2,'Issues');

-- Dumping data for table forum_z_db.users: ~23 rows (approximately)
INSERT INTO `users` (`user_id`, `first_name`, `last_name`, `username`, `password_hash`, `email`, `user_role_id`, `created_at`, `is_blocked`, `is_confirmed`, `is_deactivated`) VALUES
	(1, 'Pavel', 'Shahov', 'shahov_boss', '$2b$12$iSJB2lXfS47/FBhetqoaA.H3rIjEfaYDq1b61RWdlFjp4ySytATvq', 'pavel@abv.bg', 1, '2026-12-10 22:02:57', 0, 0, 0),
	(3, 'Georgi', 'Vasilev', 'fang_boss', '$2b$12$0TOxQtx9zyDoZM8fg8wWDuLSW6I9/pI7OI6J6cdPVEJDIijBo9P.u', 'fang@abv.bg', 1, '2026-12-10 22:06:10', 0, 0, 0),
	(4, 'Tsvetelin', 'Istatkov', 'cuco_boss', '$2b$12$FkKGAG0V0.XV8yKSdzKeaOo6BT9U0VNmdWnKxw2XQRXMg2a8YFsFu', 'cuco@abv.bg', 1, '2026-12-10 22:25:22', 0, 0, 0),
	(5, 'Pesho', 'IsHere', 'finally', '$2b$12$qBczN9/bmJEs1/4vlmCR6unKygeHSIZ7QcXS/tOS5KdmU7sK2BZo2', 'pepi@abv.bg', 2, '2026-12-10 22:26:53', 0, 0, 0),
	(6, 'Ella', 'Vator', 'ellavator', '$2b$12$cuXrP/R.qAAKXcq2GdE1juHjFDYMi7z5yIb5PnD6VCMFnl7958AW2', 'ella.vator@example.com', 2, '2026-12-10 22:31:18', 0, 0, 0),
	(7, 'Oliver', 'Smith', 'oliversmith', '$2b$12$wOIJXoMJAmAfd2AwQD35/.FEaINXm9kZN0DN1QCiDraZFhdEJaiUa', 'oliver.smith@example.com', 2, '2026-12-10 22:34:24', 0, 0, 0),
	(8, 'Justin', 'Time', 'justintime', '$2b$12$XkVZku.z90QpT6lREOvEoe7u7oioD.B46QCxBEvsMgYj1PNYvOK12', 'justin.time@example.com', 2, '2026-12-10 22:34:39', 0, 0, 0),
	(9, 'Sophia', 'Johnson', 'sophiaj', '$2b$12$FGVLczMTOx3tZOdEQcCRSOzT9vbRh9kqGbN.aOUcuImGB/XDTVSoO', 'sophia.johnson@example.com', 2, '2026-12-10 22:34:48', 0, 0, 0),
	(10, 'Lucas', 'Brown', 'lucasbrown', '$2b$12$g3s38IthnxfnzSKvZLnASephdSA/LOohJmHHjnvEN.Ife.tRTK6iC', 'lucas.brown@example.com', 2, '2026-12-10 22:34:58', 0, 0, 0),
	(11, 'Paige', 'Turner', 'pageturner', '$2b$12$5ytKnwRVSA3oFVdi0DNAg.jjacfGzpUm3LMUum1Vq4WVoxaR92qNK', 'paige.turner@example.com', 2, '2026-12-10 22:35:05', 0, 0, 0),
	(12, 'Barry', 'Cade', 'barrycade', '$2b$12$t3SD00MZ18VMu8UgQr2FXO.N8yHasDaV.HyswVGu/LFh.WgMJkQfC', 'barry.cade@example.com', 2, '2026-12-10 22:35:17', 0, 0, 0),
	(13, 'Emma', 'Wilson', 'emmawilson', '$2b$12$ebzOTk1HvlNig1fMFGf0IuCLtRqk.75MqgXidYOotA//SyWUAmAPK', 'emma.wilson@example.com', 2, '2026-12-10 22:35:23', 0, 0, 0),
	(14, 'Daniel', 'Taylor', 'danieltaylor', '$2b$12$HTJWh/RyrggqbYRBJCQuLe1iqkcUy8gk6Loikg3ddaa1tUPfLjtfi', 'daniel.taylor@example.com', 2, '2026-12-10 22:35:37', 0, 0, 0),
	(15, 'Chris', 'P Bacon', 'chrispbacon', '$2b$12$Cd/jZ7dUmB5FQP.YsaFlS.IYg9JRS.ly/iiHxm0hPYy0CdlO24Dfe', 'chris.bacon@example.com', 2, '2026-12-10 22:35:45', 0, 0, 0),
	(16, 'Isabella', 'Martinez', 'isabellam', '$2b$12$kOfM7SMdrlP0oSt8/t8DRu8arbLhvJQPen/9P5XVdlvHnwxcpTRzW', 'isabella.martinez@example.com', 2, '2026-12-10 22:35:51', 0, 0, 0),
	(17, 'Al', 'Beback', 'albebac', '$2b$12$ykCT8qdhq0C6GICwELc3FeSled3TLw3NZl5WM7jn3UlWEJL2RC8rK', 'al.beback@example.com', 2, '2026-12-10 22:35:57', 0, 0, 0),
	(18, 'Henry', 'Anderson', 'henryanderson', '$2b$12$RNWoCS3JGmuhRS.d6DFP6.gQIQhx5vaftecWJDTl5Gw.72zWguyb.', 'henry.anderson@example.com', 2, '2026-12-10 22:36:02', 0, 0, 0),
	(19, 'Amelia', 'Thomas', 'ameliathomas', '$2b$12$D9gtQ1ox8ATz48eLrJ5HeOacKK38CQjefQ31.KWSsBwNvJrY8GeK.', 'amelia.thomas@example.com', 2, '2026-12-10 22:36:08', 0, 0, 0),
	(20, 'Anita', 'Bath', 'anitabath', '$2b$12$2bvtM.V2Bst32jXFMzkf4esDN6eQIPfFUOsbnOJE4mLu.yqnkkX0q', 'anita.bath@example.com', 2, '2026-12-10 22:36:14', 0, 0, 0),
	(21, 'Benjamin', 'Clark', 'benjaminclark', '$2b$12$hBRWhHODAcc2kFDSHnXpKuvcfIOD1f4MZEGLwpZexb8XRk96BzVIe', 'benjamin.clark@example.com', 2, '2026-12-10 22:36:21', 0, 0, 0),
	(22, 'Sal', 'Monella', 'salmonella', '$2b$12$rHGBTiOj6Cz1mJTnoysYeO97FKmBH.PH0WkiqrsxshMuzpL1mCaW.', 'sal.monella@example.com', 2, '2026-12-10 22:36:27', 0, 0, 0),
	(23, 'Charlotte', 'Davis', 'charlottedavis', '$2b$12$N6YtxOYVsoHzytqfD3Lq7O9ft4cj5nho0wQMsDfaeTEliEOA8AmZm', 'charlotte.davis@example.com', 2, '2026-12-10 22:36:32', 0, 0, 0),
	(24, 'Mike', 'Rochip', 'mikerchip', '$2b$12$fOM3NWhmAnjaPocXifKGD.WWUeNzgtOGMWXtPBI5S/rs2hRP0OadW', 'mike.rochip@example.com', 2, '2026-12-10 22:36:46', 0, 0, 0);


INSERT IGNORE INTO `topics` (`topic_id`,`title`,`content`,`is_locked`,`is_private`,`author_id`,`category_id`,`created_at`) VALUES
  (1,'What are you playing this weekend?','Share what you are planning to play this weekend and why. I am trying to pick between a long RPG and something short.',0,0,2,1,'2026-11-01 10:00:00'),
  (2,'Game crashes on startup after the latest update','Since the last patch my game crashes to desktop right after the logo screen. Drivers are up to date and I already verified the game files.',0,0,3,2,'2026-11-03 18:30:00'),
  (3,'Best co-op games to play with friends','Looking for recommendations for co-op games that work well with 3 or 4 players and do not need hours of setup.',0,0,4,1,'2026-11-05 20:15:00'),
  (4,'Controller is not detected in big picture mode','My gamepad works in the system settings but is not detected inside the launcher big picture mode. Any ideas what could cause it?',1,0,5,2,'2026-11-07 09:45:00'),
  (5,'Planning our clan tournament schedule','Private thread for organizing the tournament. Please suggest dates and the game format so we can vote on them this week.',0,1,2,1,'2026-11-10 21:00:00');

INSERT IGNORE INTO `replies` (`reply_id`,`content`,`topic_id`,`author_id`,`created_at`) VALUES
  (1,'I will finally start the big RPG I have been postponing.',1,3,'2026-11-01 11:00:00'),
  (2,'Probably some relaxing farming sim, I need a break.',1,4,'2026-11-01 12:20:00'),
  (3,'Try running the launcher as administrator and disable overlays.',2,4,'2026-11-03 19:10:00'),
  (4,'Rolling back the graphics driver fixed the same crash for me.',2,5,'2026-11-03 20:05:00'),
  (5,'Thanks, the driver rollback worked. Marking it as best reply!',2,3,'2026-11-04 08:30:00'),
  (6,'Any of the survival co-op games work great with four players.',3,2,'2026-11-05 21:00:00'),
  (7,'Racing and party games are the easiest to set up.',3,5,'2026-11-06 10:40:00'),
  (8,'Have you tried unplugging other USB devices first?',4,2,'2026-11-07 10:30:00'),
  (9,'Saturday evening works best for me.',5,3,'2026-11-10 22:10:00');

-- Best replies (set after replies exist because of the composite FK)
UPDATE `topics` SET `best_reply_id` = 5 WHERE `topic_id` = 2;
UPDATE `topics` SET `best_reply_id` = 6 WHERE `topic_id` = 3;

-- reaction: 1 = like, 0 = dislike
INSERT IGNORE INTO `reactions` (`user_id`,`reply_id`,`reaction`) VALUES
  (2,5,1),
  (4,5,1),
  (5,5,1),
  (3,6,1),
  (5,6,1),
  (4,3,1),
  (2,4,1),
  (3,7,1),
  (5,2,0),
  (2,1,1),
  (4,1,0);

INSERT IGNORE INTO `topics_invited_users` (`topic_id`,`user_id`,`is_accepted`,`answered_at`) VALUES
  (5,3,1,'2026-11-10 22:00:00'),
  (5,4,0,NULL),
  (5,5,0,'2026-11-11 08:00:00');
