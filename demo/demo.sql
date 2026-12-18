BEGIN TRANSACTION;
CREATE TABLE app_logs (
	id INTEGER NOT NULL, 
	timestamp DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	channel VARCHAR(255) NOT NULL, 
	level VARCHAR(50) NOT NULL, 
	message TEXT NOT NULL, 
	context JSON, 
	PRIMARY KEY (id)
);
INSERT INTO "app_logs" VALUES(1,'2026-11-14 09:27:28.886765','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(2,'2026-11-11 09:27:28.886890','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Microsoft 365", "PEC"]}');
INSERT INTO "app_logs" VALUES(3,'2026-11-22 09:27:28.886925','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(4,'2026-12-16 09:27:28.886946','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Dominio"]}');
INSERT INTO "app_logs" VALUES(5,'2026-12-01 09:27:28.886965','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Zimbra Mail 3D", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(6,'2026-11-15 09:27:28.886980','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Dominio", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(7,'2026-11-10 09:27:28.886996','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Microsoft 365", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(8,'2026-11-25 09:27:28.887011','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Microsoft 365", "Hosting"]}');
INSERT INTO "app_logs" VALUES(9,'2026-11-26 09:27:28.887025','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Dominio", "Hosting"]}');
INSERT INTO "app_logs" VALUES(10,'2026-11-29 09:27:28.887041','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "PEC"]}');
INSERT INTO "app_logs" VALUES(11,'2026-12-02 09:27:28.887055','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Dominio", "PEC"]}');
INSERT INTO "app_logs" VALUES(12,'2026-12-08 09:27:28.887076','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(13,'2026-12-01 09:27:28.887089','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(14,'2026-12-08 09:27:28.887101','stats','INFO','Anteprima','{"action": "modifica", "services": ["Zimbra Mail 3D", "PEC"]}');
INSERT INTO "app_logs" VALUES(15,'2026-11-10 09:27:28.887116','stats','INFO','Anteprima','{"action": "modifica", "services": ["Hosting", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(16,'2026-11-24 09:27:28.887129','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Hosting", "PEC"]}');
INSERT INTO "app_logs" VALUES(17,'2026-12-12 09:27:28.887141','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "PEC"]}');
INSERT INTO "app_logs" VALUES(18,'2026-12-01 09:27:28.887154','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(19,'2026-11-15 09:27:28.887166','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Microsoft 365", "Dominio"]}');
INSERT INTO "app_logs" VALUES(20,'2026-11-21 09:27:28.887177','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(21,'2026-11-09 09:27:28.887189','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Dominio", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(22,'2026-11-23 09:27:28.887200','stats','INFO','Anteprima','{"action": "modifica", "services": ["PEC", "Hosting"]}');
INSERT INTO "app_logs" VALUES(23,'2026-11-21 09:27:28.887213','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(24,'2026-11-26 09:27:28.887226','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Dominio", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(25,'2026-11-15 09:27:28.887238','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(26,'2026-11-13 09:27:28.887251','stats','INFO','Anteprima','{"action": "attivazione", "services": ["PEC", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(27,'2026-12-03 09:27:28.887267','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Hosting", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(28,'2026-11-11 09:27:28.887282','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Microsoft 365", "Dominio"]}');
INSERT INTO "app_logs" VALUES(29,'2026-11-18 09:27:28.887308','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Hosting"]}');
INSERT INTO "app_logs" VALUES(30,'2026-11-17 09:27:28.887323','stats','INFO','Anteprima','{"action": "modifica", "services": ["PEC", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(31,'2026-12-04 09:27:28.887335','stats','INFO','Anteprima','{"action": "attivazione", "services": ["PEC", "Dominio"]}');
INSERT INTO "app_logs" VALUES(32,'2026-11-25 09:27:28.887350','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(33,'2026-12-07 09:27:28.887362','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "PEC"]}');
INSERT INTO "app_logs" VALUES(34,'2026-12-10 09:27:28.887413','stats','INFO','Anteprima','{"action": "modifica", "services": ["Dominio", "PEC"]}');
INSERT INTO "app_logs" VALUES(35,'2026-12-03 09:27:28.887432','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Dominio", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(36,'2026-12-15 09:27:28.887448','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(37,'2026-11-24 09:27:28.887462','stats','INFO','Anteprima','{"action": "modifica", "services": ["Dominio", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(38,'2026-12-18 09:27:28.887476','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(39,'2026-11-18 09:27:28.887492','stats','INFO','Anteprima','{"action": "disdetta", "services": ["PEC", "Hosting"]}');
INSERT INTO "app_logs" VALUES(40,'2026-11-23 09:27:28.887505','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(41,'2026-12-13 09:27:28.887523','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Hosting", "PEC"]}');
INSERT INTO "app_logs" VALUES(42,'2026-11-10 09:27:28.887535','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Dominio"]}');
INSERT INTO "app_logs" VALUES(43,'2026-11-27 09:27:28.887547','stats','INFO','Anteprima','{"action": "modifica", "services": ["Dominio", "Hosting"]}');
INSERT INTO "app_logs" VALUES(44,'2026-11-11 09:27:28.887560','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(45,'2026-11-26 09:27:28.887572','stats','INFO','Anteprima','{"action": "modifica", "services": ["Zimbra Mail 3D", "Dominio"]}');
INSERT INTO "app_logs" VALUES(46,'2026-12-06 09:27:28.887582','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(47,'2026-12-05 09:27:28.887597','stats','INFO','Anteprima','{"action": "modifica", "services": ["PEC", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(48,'2026-12-09 09:27:28.887611','stats','INFO','Anteprima','{"action": "modifica", "services": ["Microsoft 365", "Hosting"]}');
INSERT INTO "app_logs" VALUES(49,'2026-12-04 09:27:28.887623','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(50,'2026-11-16 09:27:28.887635','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Microsoft 365", "Dominio"]}');
INSERT INTO "app_logs" VALUES(51,'2026-12-10 09:27:28.887646','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(52,'2026-12-16 09:27:28.887659','stats','INFO','Anteprima','{"action": "modifica", "services": ["Zimbra Mail 3D", "Dominio"]}');
INSERT INTO "app_logs" VALUES(53,'2026-11-21 09:27:28.887671','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(54,'2026-12-18 09:27:28.887683','stats','INFO','Anteprima','{"action": "attivazione", "services": ["PEC", "Hosting"]}');
INSERT INTO "app_logs" VALUES(55,'2026-11-11 09:27:28.887694','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(56,'2026-12-09 09:27:28.887706','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Dominio", "Zimbra Mail 3D"]}');
INSERT INTO "app_logs" VALUES(57,'2026-11-20 09:27:28.887717','stats','INFO','Anteprima','{"action": "disdetta", "services": ["Zimbra Mail 3D", "Hosting"]}');
INSERT INTO "app_logs" VALUES(58,'2026-12-07 09:27:28.887733','stats','INFO','Anteprima','{"action": "modifica", "services": ["PEC", "Hosting"]}');
INSERT INTO "app_logs" VALUES(59,'2026-12-02 09:27:28.887745','stats','INFO','Anteprima','{"action": "attivazione", "services": ["Zimbra Mail 3D", "Dominio"]}');
INSERT INTO "app_logs" VALUES(60,'2026-12-18 09:27:28.887758','stats','INFO','Anteprima','{"action": "modifica", "services": ["Hosting", "Dominio"]}');
INSERT INTO "app_logs" VALUES(61,'2026-12-18 09:27:42','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(62,'2026-12-18 09:27:51','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(63,'2026-12-18 09:33:45','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(64,'2026-12-18 09:33:54','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(65,'2026-10-02 09:40:00.013716','mail','ERROR','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(66,'2026-10-19 09:40:00.013789','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(67,'2026-10-09 09:40:00.013831','mail','INFO','Email inviata.','{"recipient": "amministrazione@studiobianchi.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(68,'2026-11-24 09:40:00.013850','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(69,'2026-10-19 09:40:00.013867','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(70,'2026-10-09 09:40:00.013883','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(71,'2026-10-29 09:40:00.013901','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(72,'2026-11-29 09:40:00.013917','mail','INFO','Email inviata.','{"recipient": "amministrazione@studiobianchi.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(73,'2026-11-29 09:40:00.013931','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(74,'2026-10-30 09:40:00.013955','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(75,'2026-12-17 09:40:00.013970','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(76,'2026-12-10 09:40:00.013985','mail','INFO','Email inviata.','{"recipient": "amministrazione@studiobianchi.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(77,'2026-10-04 09:40:00.014000','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(78,'2026-11-10 09:40:00.014020','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(79,'2026-11-14 09:40:00.014036','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(80,'2026-10-03 09:40:00.014050','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(81,'2026-10-30 09:40:00.014065','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(82,'2026-10-25 09:40:00.014079','mail','ERROR','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(83,'2026-10-06 09:40:00.014092','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(84,'2026-12-01 09:40:00.014107','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(85,'2026-12-06 09:40:00.014122','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(86,'2026-12-01 09:40:00.014139','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(87,'2026-11-21 09:40:00.014152','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(88,'2026-10-24 09:40:00.014165','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(89,'2026-11-10 09:40:00.014178','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(90,'2026-10-15 09:40:00.014192','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(91,'2026-10-06 09:40:00.014206','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(92,'2026-10-11 09:40:00.014221','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(93,'2026-10-27 09:40:00.014233','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(94,'2026-11-19 09:40:00.014245','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(95,'2026-12-15 09:40:00.014258','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(96,'2026-10-02 09:40:00.014274','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(97,'2026-11-28 09:40:00.014287','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(98,'2026-11-07 09:40:00.014300','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(99,'2026-10-06 09:40:00.014312','mail','ERROR','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(100,'2026-12-05 09:40:00.014376','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(101,'2026-11-21 09:40:00.014394','mail','INFO','Email inviata.','{"recipient": "segreteria@farmaciacentrale.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(102,'2026-10-06 09:40:00.014412','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(103,'2026-11-12 09:40:00.014426','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(104,'2026-12-10 09:40:00.014440','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(105,'2026-10-18 09:40:00.014452','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(106,'2026-11-04 09:40:00.014465','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(107,'2026-10-27 09:40:00.014478','mail','INFO','Email inviata.','{"recipient": "amministrazione@studiobianchi.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(108,'2026-12-16 09:40:00.014491','mail','INFO','Email inviata.','{"recipient": "ced@metalpress.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(109,'2026-10-25 09:40:00.014504','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(110,'2026-12-03 09:40:00.014565','mail','INFO','Email inviata.','{"recipient": "it@rossi-impianti.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(111,'2026-10-02 09:40:00.014588','mail','INFO','Email inviata.','{"recipient": "sistemi@logimarket.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(112,'2026-12-13 09:40:00.014603','mail','INFO','Email inviata.','{"recipient": "info@ortofrutta.it", "subject": "Conferma attivazione servizi richiesti OPIQUAD", "services": ["Microsoft 365"]}');
INSERT INTO "app_logs" VALUES(113,'2026-12-18 09:40:33','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(114,'2026-12-18 09:40:35','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(115,'2026-12-18 09:42:00','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(116,'2026-12-18 09:42:03','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(117,'2026-12-18 09:52:24','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(118,'2026-12-18 09:52:27','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(119,'2026-12-18 09:52:31','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(120,'2026-12-18 09:52:32','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(121,'2026-12-18 09:52:35','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(122,'2026-12-18 09:52:37','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(123,'2026-12-18 09:52:55','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(124,'2026-12-18 09:52:57','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(125,'2026-12-18 09:53:01','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(126,'2026-12-18 09:53:04','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(127,'2026-12-18 09:53:06','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(128,'2026-12-18 09:53:09','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(129,'2026-12-18 09:54:59','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(130,'2026-12-18 09:55:02','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(131,'2026-12-18 09:55:05','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(132,'2026-12-18 09:55:08','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(133,'2026-12-18 09:55:11','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(134,'2026-12-18 09:55:13','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(135,'2026-12-18 09:55:26','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(136,'2026-12-18 09:55:30','stats','INFO','Anteprima email generata.','{"action": "attivazione", "services": ["Microsoft 365", "Posta Elettronica Certificata"], "user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(137,'2026-12-18 10:03:14','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
INSERT INTO "app_logs" VALUES(138,'2026-12-18 10:03:30','activity','INFO','Accesso eseguito (locale).','{"user_id": 1, "username": "admin"}');
CREATE TABLE app_settings (
	"key" VARCHAR(100) NOT NULL, 
	value JSON NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY ("key")
);
CREATE TABLE assignments (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	assignment_type VARCHAR(20) NOT NULL, 
	price NUMERIC(10, 2) NOT NULL, 
	billing_cycle VARCHAR(20) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE, 
	status VARCHAR(20) NOT NULL, 
	notes TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE, 
	FOREIGN KEY(customer_id) REFERENCES customers (id) ON DELETE RESTRICT
);
INSERT INTO "assignments" VALUES(1,1,1,'noleggio',35,'monthly','2026-03-01','2027-01-05','active','Contratto 2026/14','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "assignments" VALUES(2,2,1,'noleggio',35,'monthly','2026-03-01','2027-01-05','active','Contratto 2026/14','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "assignments" VALUES(3,6,2,'vendita',420,'one_time','2026-10-12',NULL,'completed',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
CREATE TABLE attributes (
	id INTEGER NOT NULL, 
	product_type_id INTEGER NOT NULL, 
	attribute_name VARCHAR(100) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT idx_type_attribute UNIQUE (product_type_id, attribute_name), 
	FOREIGN KEY(product_type_id) REFERENCES product_types (id) ON DELETE CASCADE
);
INSERT INTO "attributes" VALUES(1,1,'Modello');
INSERT INTO "attributes" VALUES(2,1,'Marca');
INSERT INTO "attributes" VALUES(3,2,'Porte');
CREATE TABLE customers (
	id INTEGER NOT NULL, 
	opiquad_customer_id VARCHAR(255), 
	name VARCHAR(255) NOT NULL, 
	contact_info TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (opiquad_customer_id)
);
INSERT INTO "customers" VALUES(1,NULL,'Rossi Impianti Srl','amministrazione@rossi.it','2026-12-18 09:27:28');
INSERT INTO "customers" VALUES(2,NULL,'Studio Bianchi',NULL,'2026-12-18 09:27:28');
INSERT INTO "customers" VALUES(3,NULL,'Metalpress Spa','ced@metalpress.it','2026-12-18 09:40:00');
INSERT INTO "customers" VALUES(4,NULL,'Logimarket Srl','sistemi@logimarket.it','2026-12-18 09:40:00');
CREATE TABLE magazzino_logs (
	id INTEGER NOT NULL, 
	timestamp DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	user_id INTEGER, 
	username VARCHAR(255), 
	action VARCHAR(255) NOT NULL, 
	target_type VARCHAR(100), 
	target_id INTEGER, 
	details JSON, 
	PRIMARY KEY (id)
);
INSERT INTO "magazzino_logs" VALUES(1,'2026-12-18 09:27:28',1,'admin','product_type_create','ProductType',1,'{"name": "Firewall"}');
INSERT INTO "magazzino_logs" VALUES(2,'2026-12-18 09:27:28',1,'admin','attribute_create','Attribute',1,'{"name": "Modello", "product_type_id": 1}');
INSERT INTO "magazzino_logs" VALUES(3,'2026-12-18 09:27:28',1,'admin','attribute_create','Attribute',2,'{"name": "Marca", "product_type_id": 1}');
INSERT INTO "magazzino_logs" VALUES(4,'2026-12-18 09:27:28',1,'admin','product_type_create','ProductType',2,'{"name": "Switch"}');
INSERT INTO "magazzino_logs" VALUES(5,'2026-12-18 09:27:28',1,'admin','attribute_create','Attribute',3,'{"name": "Porte", "product_type_id": 2}');
INSERT INTO "magazzino_logs" VALUES(6,'2026-12-18 09:27:28',1,'admin','product_create_bulk','Product',NULL,'{"created_count": 5, "serial_numbers": ["FGT60F001", "FGT60F002", "FGT60F003", "FGT60F004", "FGT60F005"]}');
INSERT INTO "magazzino_logs" VALUES(7,'2026-12-18 09:27:28',1,'admin','product_create_bulk','Product',NULL,'{"created_count": 2, "serial_numbers": ["FGT40F010", "FGT40F011"]}');
INSERT INTO "magazzino_logs" VALUES(8,'2026-12-18 09:27:28',1,'admin','product_create_bulk','Product',NULL,'{"created_count": 3, "serial_numbers": ["SW24-01", "SW24-02", "SW24-03"]}');
INSERT INTO "magazzino_logs" VALUES(9,'2026-12-18 09:27:28',1,'admin','customer_create','Customer',1,'{"name": "Rossi Impianti Srl"}');
INSERT INTO "magazzino_logs" VALUES(10,'2026-12-18 09:27:28',1,'admin','customer_create','Customer',2,'{"name": "Studio Bianchi"}');
INSERT INTO "magazzino_logs" VALUES(11,'2026-12-18 09:27:28',1,'admin','warranty_type_create','WarrantyType',1,'{"name": "FortiCare 12 mesi", "duration_months": 12}');
INSERT INTO "magazzino_logs" VALUES(12,'2026-12-18 09:27:28',1,'admin','assignment_create','Assignment',1,'{"serial_number": "FGT60F001", "customer_id": 1, "assignment_type": "noleggio", "price": "35.00", "billing_cycle": "monthly", "start_date": "2026-03-01", "end_date": "2027-01-05"}');
INSERT INTO "magazzino_logs" VALUES(13,'2026-12-18 09:27:28',1,'admin','warranty_create','ProductWarranty',1,'{"serial_number": "FGT60F001", "warranty_type": "FortiCare 12 mesi", "end_date": "2027-03-01"}');
INSERT INTO "magazzino_logs" VALUES(14,'2026-12-18 09:27:28',1,'admin','assignment_create','Assignment',2,'{"serial_number": "FGT60F002", "customer_id": 1, "assignment_type": "noleggio", "price": "35.00", "billing_cycle": "monthly", "start_date": "2026-03-01", "end_date": "2027-01-05"}');
INSERT INTO "magazzino_logs" VALUES(15,'2026-12-18 09:27:28',1,'admin','warranty_create','ProductWarranty',2,'{"serial_number": "FGT60F002", "warranty_type": "FortiCare 12 mesi", "end_date": "2027-03-01"}');
INSERT INTO "magazzino_logs" VALUES(16,'2026-12-18 09:27:28',1,'admin','assignment_create','Assignment',3,'{"serial_number": "FGT40F010", "customer_id": 2, "assignment_type": "vendita", "price": "420.00", "billing_cycle": "one_time", "start_date": "2026-10-12", "end_date": null}');
INSERT INTO "magazzino_logs" VALUES(17,'2026-12-18 09:27:28',1,'admin','warranty_create','ProductWarranty',3,'{"serial_number": "FGT40F010", "warranty_type": "FortiCare 12 mesi", "end_date": "2027-10-12"}');
INSERT INTO "magazzino_logs" VALUES(18,'2026-12-18 09:40:00',1,'admin','customer_create','Customer',3,'{"name": "Metalpress Spa"}');
INSERT INTO "magazzino_logs" VALUES(19,'2026-12-18 09:40:00',1,'admin','customer_create','Customer',4,'{"name": "Logimarket Srl"}');
CREATE TABLE product_attribute_values (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	attribute_id INTEGER NOT NULL, 
	value VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT idx_product_attribute UNIQUE (product_id, attribute_id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE, 
	FOREIGN KEY(attribute_id) REFERENCES attributes (id) ON DELETE CASCADE
);
INSERT INTO "product_attribute_values" VALUES(1,1,1,'FortiGate 60F');
INSERT INTO "product_attribute_values" VALUES(2,1,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(3,2,1,'FortiGate 60F');
INSERT INTO "product_attribute_values" VALUES(4,2,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(5,3,1,'FortiGate 60F');
INSERT INTO "product_attribute_values" VALUES(6,3,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(7,4,1,'FortiGate 60F');
INSERT INTO "product_attribute_values" VALUES(8,4,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(9,5,1,'FortiGate 60F');
INSERT INTO "product_attribute_values" VALUES(10,5,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(11,6,1,'FortiGate 40F');
INSERT INTO "product_attribute_values" VALUES(12,6,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(13,7,1,'FortiGate 40F');
INSERT INTO "product_attribute_values" VALUES(14,7,2,'Fortinet');
INSERT INTO "product_attribute_values" VALUES(15,8,3,'24');
INSERT INTO "product_attribute_values" VALUES(16,9,3,'24');
INSERT INTO "product_attribute_values" VALUES(17,10,3,'24');
CREATE TABLE product_types (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
INSERT INTO "product_types" VALUES(1,'Firewall','2026-12-18 09:27:28');
INSERT INTO "product_types" VALUES(2,'Switch','2026-12-18 09:27:28');
CREATE TABLE product_warranties (
	id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	warranty_type_id INTEGER NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	notes TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(product_id) REFERENCES products (id) ON DELETE CASCADE, 
	FOREIGN KEY(warranty_type_id) REFERENCES warranty_types (id) ON DELETE RESTRICT
);
INSERT INTO "product_warranties" VALUES(1,1,1,'2026-03-01','2027-03-01','Creata con l''assegnazione #1','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "product_warranties" VALUES(2,2,1,'2026-03-01','2027-03-01','Creata con l''assegnazione #2','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "product_warranties" VALUES(3,6,1,'2026-10-12','2027-10-12','Creata con l''assegnazione #3','2026-12-18 09:27:28','2026-12-18 09:27:28');
CREATE TABLE products (
	id INTEGER NOT NULL, 
	serial_number VARCHAR(255) NOT NULL, 
	product_type_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	notes TEXT, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (serial_number), 
	FOREIGN KEY(product_type_id) REFERENCES product_types (id)
);
INSERT INTO "products" VALUES(1,'FGT60F001',1,'assegnato','DDT 1234','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(2,'FGT60F002',1,'assegnato','DDT 1234','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(3,'FGT60F003',1,'disponibile','DDT 1234','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(4,'FGT60F004',1,'disponibile','DDT 1234','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(5,'FGT60F005',1,'disponibile','DDT 1234','2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(6,'FGT40F010',1,'venduto',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(7,'FGT40F011',1,'disponibile',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(8,'SW24-01',2,'usato',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(9,'SW24-02',2,'usato',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
INSERT INTO "products" VALUES(10,'SW24-03',2,'usato',NULL,'2026-12-18 09:27:28','2026-12-18 09:27:28');
CREATE TABLE recipients (
	email VARCHAR(255) NOT NULL, 
	send_count INTEGER NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (email)
);
INSERT INTO "recipients" VALUES('it@rossi-impianti.it',9,'2026-12-18 09:40:00','2026-12-18 09:40:00');
INSERT INTO "recipients" VALUES('amministrazione@studiobianchi.it',19,'2026-12-18 09:40:00','2026-12-18 09:40:00');
INSERT INTO "recipients" VALUES('ced@metalpress.it',6,'2026-12-18 09:40:00','2026-12-18 09:40:00');
INSERT INTO "recipients" VALUES('info@ortofrutta.it',13,'2026-12-18 09:40:00','2026-12-18 09:40:00');
INSERT INTO "recipients" VALUES('sistemi@logimarket.it',17,'2026-12-18 09:40:00','2026-12-18 09:40:00');
INSERT INTO "recipients" VALUES('segreteria@farmaciacentrale.it',4,'2026-12-18 09:40:00','2026-12-18 09:40:00');
CREATE TABLE services (
	id VARCHAR(50) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	disabled BOOLEAN NOT NULL, 
	kind VARCHAR(20) DEFAULT 'standard' NOT NULL, 
	heading VARCHAR(255), 
	fields JSON, 
	body_template TEXT, 
	subject_template VARCHAR(500), 
	intro TEXT, 
	intro_footer TEXT, 
	remove_commerciale_cc BOOLEAN DEFAULT '0' NOT NULL, 
	sort_order INTEGER DEFAULT '0' NOT NULL, 
	builtin BOOLEAN DEFAULT '0' NOT NULL, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	updated_at DATETIME, 
	PRIMARY KEY (id)
);
INSERT INTO "services" VALUES('s-1','Zimbra Mail 3D',0,'standard','POSTA ELETTRONICA ZIMBRA MAIL 3D','[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}, {"name": "basic-smart", "label": "Caselle Basic Smart", "type": "number", "default": "0", "min": 0, "col": 3}, {"name": "smart", "label": "Caselle Smart", "type": "number", "default": "0", "min": 0, "col": 3}, {"name": "basic-plus", "label": "Caselle Basic Plus", "type": "number", "default": "0", "min": 0, "col": 3}, {"name": "plus", "label": "Caselle Plus", "type": "number", "default": "0", "min": 0, "col": 3}, {"name": "gb", "label": "Quota GB", "type": "number", "required": true, "default": "10", "min": 10, "col": 3}, {"name": "email", "label": "Email amministratore", "type": "email", "required": true, "col": 5}, {"name": "password", "label": "Password amministratore", "type": "text", "required": true, "col": 4}, {"name": "utenti", "label": "Caselle utente create", "type": "textarea", "col": 12, "placeholder": "Una casella per riga, con le relative credenziali\u2026"}]','<p>Piattaforma di posta elettronica collaborativa che integra email, calendario e contatti in un’unica interfaccia sicura e personalizzabile.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
{% if basic_smart and basic_smart != ''0'' %}<p><strong>Numero caselle BASIC SMART:</strong> {{ basic_smart }}</p>{% endif %}
{% if smart and smart != ''0'' %}<p><strong>Numero caselle SMART:</strong> {{ smart }}</p>{% endif %}
{% if basic_plus and basic_plus != ''0'' %}<p><strong>Numero caselle BASIC PLUS:</strong> {{ basic_plus }}</p>{% endif %}
{% if plus and plus != ''0'' %}<p><strong>Numero caselle PLUS:</strong> {{ plus }}</p>{% endif %}
<p><strong>Numero GB di spazio:</strong> {{ gb }}</p>
<p><strong>Casella amministratore:</strong> {{ email }}</p>
<p><strong>Password:</strong> {{ password }}</p>
{% if utenti %}<p><strong>Sono state create le seguenti caselle di posta:</strong><br>{{ utenti | nl2br }}</p>{% endif %}',NULL,NULL,NULL,0,0,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-2','Microsoft 365',0,'standard','MICROSOFT 365','[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}, {"name": "licenze", "label": "Licenze e quantit\u00e0", "type": "textarea", "required": true, "col": 6, "placeholder": "Una licenza per riga, con la quantit\u00e0\u2026"}, {"name": "utenti", "label": "Utenti Microsoft creati", "type": "textarea", "col": 6, "placeholder": "Un utente per riga, con le relative credenziali\u2026"}]','<p>Soluzione Microsoft per produttività e collaborazione aziendale: email, documenti e applicazioni accessibili da qualsiasi dispositivo.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Tipologia di licenze:</strong><br>{{ licenze | nl2br }}</p>
{% if utenti %}<p><strong>Sono state create le seguenti caselle di posta:</strong><br>{{ utenti | nl2br }}</p>{% endif %}
<p><strong>Vuoi aumentare la sicurezza del tuo account Microsoft 365?</strong><br>
L''autenticazione a più fattori (MFA) aggiunge un ulteriore livello di protezione al tuo account. Segui la guida per configurarla in pochi minuti: https://www.opiquad.it/microsoft-365-mfa/</p>',NULL,NULL,NULL,0,1,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-3','Email Security',0,'standard','EMAIL SECURITY','[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}, {"name": "server", "label": "Server Email Security", "type": "select", "required": true, "col": 5, "default": "https://esva01cl03.promo.it", "options": [{"value": "https://esva01cl01.promo.it", "label": "esva01cl01.promo.it"}, {"value": "https://esva01cl02.promo.it", "label": "esva01cl02.promo.it"}, {"value": "https://esva01cl03.promo.it", "label": "esva01cl03.promo.it"}]}]','<p>Protezione avanzata contro spam, phishing e malware per garantire la sicurezza della tua posta elettronica.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p>Il nuovo filtro EMAIL SECURITY sarà attivo completamente entro massimo 24 ore dalla ricezione di questa email.</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p>-- portale di accesso utente --<br>
permette di gestire i propri filtri personalizzandoli per account ed inoltre di recuperare le email filtrate (quelle di spam fino un massimo di 28 giorni, quelle consegnate nella propria casella per un massimo di 5 giorni).</p>
<p><strong>Link di accesso:</strong> {{ server }}</p>
<p>Per accedere al pannello potete usare le password delle caselle email sopra riportate.<br>
Ti consigliamo di cambiare le password delle caselle di posta del servizio EMAIL SECURITY ogni sei mesi.</p>',NULL,NULL,NULL,0,2,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-4','OpiSMTP',0,'standard','OPISMTP','[{"name": "username", "label": "Username SMTP", "type": "text", "required": true, "col": 4}, {"name": "password", "label": "Password SMTP", "type": "text", "required": true, "col": 4}]','<p>Servizio SMTP per l’invio sicuro e affidabile di email aziendali, compatibile con ogni client di posta.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Login:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p><strong>Nome server:</strong> smtp.mail3d.it</p>
<p><strong>porta TCP:</strong> 587 (NO SSL)/465 (SSL)</p>
<p>Garantisce l''invio da qualsiasi connessione: in viaggio, da casa, in ufficio.</p>',NULL,NULL,NULL,0,3,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-5','Hosting',0,'standard','HOSTING','[{"name": "hosting", "label": "Tipo di WebHosting", "type": "select", "required": true, "col": 4, "options": [{"value": "WebHosting L", "label": "WebHosting L"}, {"value": "WebHosting XL", "label": "WebHosting XL"}, {"value": "WebHosting XXL", "label": "WebHosting XXL"}]}, {"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}, {"name": "username", "label": "Username FTP/Plesk/DB/nome DB", "type": "text", "required": true, "col": 4}, {"name": "password", "label": "Password FTP/Plesk/DB", "type": "text", "required": true, "col": 4}, {"name": "server", "label": "Server Plesk", "type": "select", "required": true, "col": 4, "default": "php8p04.opiquad.it", "options": [{"value": "php7p02.promo.it", "label": "php7p02"}, {"value": "php7p03.promo.it", "label": "php7p03"}, {"value": "php7p04.promo.it", "label": "php7p04"}, {"value": "php7p05.opiquad.it", "label": "php7p05"}, {"value": "php8p01.opiquad.it", "label": "php8p01"}, {"value": "php8p03.opiquad.it", "label": "php8p03"}, {"value": "php8p04.opiquad.it", "label": "php8p04"}]}]','{% set ips = {
  ''php7p02.promo.it'': (''212.78.2.71'', ''172.25.0.14''),
  ''php7p03.promo.it'': (''212.78.2.72'', ''172.25.0.15''),
  ''php7p04.promo.it'': (''212.78.2.74'', ''172.25.0.19''),
  ''php7p05.opiquad.it'': (''212.78.14.104'', ''172.25.0.27''),
  ''php8p01.opiquad.it'': (''212.78.2.75'', ''172.25.0.23''),
  ''php8p03.opiquad.it'': (''212.78.14.102'', ''172.25.0.25''),
  ''php8p04.opiquad.it'': (''212.78.14.103'', ''172.25.0.26''),
}.get(server, ('''', '''')) %}
<p>Spazio web performante e affidabile per ospitare il tuo sito o la tua applicazione online.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Nome servizio:</strong> {{ hosting }}</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Login:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p><strong>Server FTP:</strong> {{ server }}</p>
<p><strong>Indirizzo ip per record www:</strong> {{ ips[0] }}</p>
<p><strong>Directory per pubblicare file web:</strong> /httpdocs/</p>
<p><strong>Pannello plesk per attivare phpMyAdmin:</strong> https://{{ server }}:8443/ (usare stesse credenziali ftp o sql)</p>
<p><strong>Nome Database:</strong> {{ username }}</p>
<p><strong>Login Database:</strong> {{ username }}</p>
<p><strong>Password Database:</strong> {{ password }}</p>
<p><strong>Server Database:</strong> {{ ips[1] }}</p>
<p><strong>Pannello Plesk:</strong> https://{{ server }}:8443/</p>
<p><strong>Url statistiche:</strong> https://{{ dominio }}/plesk-stat/webstat/<br>(utente e password come hosting)</p>
<p>Puoi approfondire le caratteristiche del servizio di hosting qui: https://www.opiquad.it/hosting/</p>',NULL,NULL,NULL,0,4,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-6','Hosting Backup',0,'standard','HOSTING BACKUP','[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}]','<p>Servizio di backup automatico dei dati del tuo hosting per garantire sicurezza e ripristino immediato in caso di necessità.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Dominio hosting: </strong>{{ dominio }}</p>
<p>Il servizio HOSTING BACKUP consente di avere a disposizione, in un''area separata dal proprio sito, il contenuto presente nell''hosting ed il relativo database.<br>Le copie di backup vengono generate automaticamente ed inserite nell''apposita area riservata.<br>
Il recupero del backup potrà essere richiesto in qualsiasi momento alla divisione tecnica, scrivendo un''email a <a href="mailto:support-csi@opiquad.it">support-csi@opiquad.it</a>.</p>
<p>Il servizio Hosting Backup è conforme al GDPR e garantisce la protezione dei dati personali attraverso backup giornalieri che prevengono ogni rischio di perdita accidentale (Approfondimenti: GDPR - art. 5, comma 1, par. f).</p>',NULL,NULL,NULL,0,5,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-7','Redirect Web',0,'standard','REDIRECT WEB','[{"name": "dominio-sorgente", "label": "URL sorgente", "type": "text", "required": true, "placeholder": "https://example.com", "col": 5}, {"name": "dominio-destinazione", "label": "URL destinazione", "type": "text", "required": true, "placeholder": "https://destination.com", "col": 5}]','<p>Servizio di redirect per indirizzare automaticamente i visitatori verso il dominio desiderato.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Url sorgente:</strong> {{ dominio_sorgente }}</p>
<p><strong>Url destinazione:</strong> {{ dominio_destinazione }}</p>',NULL,NULL,NULL,0,6,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-8','OpiBox',0,'standard','OPIBOX','[{"name": "dominio", "label": "Indirizzo OpiBox", "type": "text", "required": true, "placeholder": "https://opibox.opiquad.it", "col": 6}, {"name": "username", "label": "Username amministratore cliente", "type": "text", "required": true, "col": 4}, {"name": "password", "label": "Password", "type": "text", "required": true, "col": 4}]','<p>Spazio cloud sicuro per archiviare, condividere e sincronizzare file aziendali, sempre accessibile da qualsiasi dispositivo.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Indirizzo OpiBox:</strong> {{ dominio }}</p>
<p><strong>Username amministratore:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>',NULL,NULL,NULL,0,7,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-9','Housing',0,'standard','HOUSING','[{"name": "u-rack", "label": "Unit\u00e0 rack", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "potenza", "label": "Potenza assorbita (W)", "type": "number", "required": true, "default": "0", "min": 0, "col": 3}, {"name": "banda", "label": "Banda", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "banda-unit", "label": "Unit\u00e0 banda", "type": "select", "default": "Mb/s", "options": [{"value": "Mb/s", "label": "Mb/s"}, {"value": "Gb/s", "label": "Gb/s"}], "col": 2}, {"name": "ip", "label": "IP assegnati", "type": "text", "required": true, "placeholder": "212.78.X.X, 212.78.Y.Y", "col": 5}, {"name": "assistenza", "label": "Assistenza", "type": "select", "options": [{"value": "LUN-VEN 8.30-19; SAB 9-12.30", "label": "Standard"}, {"value": "24X7 (NUMERO REPERIBILITA'' 349.4275.617)", "label": "24x7"}], "default": "LUN-VEN 8.30-19; SAB 9-12.30", "col": 5}]','<p>Soluzione dedicata per la gestione e la sicurezza dei tuoi server fisici, ospitati in infrastruttura ad alte prestazioni.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>N. unità rack:</strong> {{ u_rack }}</p>
<p><strong>Potenza assorbita:</strong> {{ potenza }}W</p>
<p><strong>Banda assegnata:</strong> {{ banda }} {{ banda_unit }}</p>
<p><strong>IP assegnati:</strong> {{ ip }}</p>
<p><strong>Assistenza promocare:</strong> {{ assistenza }}</p>
<p>Maggiori informazioni sul nostro Data Center? Visita il nuovo sito a questo link <a href="https://www.opiquad.it/op-connect/proteggere/data-center/">https://www.opiquad.it/op-connect/proteggere/data-center/</a></p>',NULL,NULL,NULL,0,8,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-10','Virtual Housing',0,'standard','VIRTUAL HOUSING','[{"name": "cpu", "label": "CPU (core)", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "ram", "label": "RAM (GB)", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "disco", "label": "Spazio disco", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "disco-unit", "label": "Unit\u00e0 disco", "type": "select", "default": "GB", "options": [{"value": "GB", "label": "GB"}, {"value": "TB", "label": "TB"}], "col": 2}, {"name": "banda", "label": "Banda", "type": "number", "required": true, "default": "0", "min": 0, "col": 2}, {"name": "banda-unit", "label": "Unit\u00e0 banda", "type": "select", "default": "Mb/s", "options": [{"value": "Mb/s", "label": "Mb/s"}, {"value": "Gb/s", "label": "Gb/s"}], "col": 2}, {"name": "ip", "label": "IP assegnati", "type": "text", "required": true, "placeholder": "212.78.X.X, 212.78.Y.Y", "col": 5}, {"name": "username", "label": "Username Sangfor", "type": "text", "required": true, "col": 4}, {"name": "password", "label": "Password Sangfor", "type": "text", "required": true, "col": 4}, {"name": "assistenza", "label": "Assistenza", "type": "select", "options": [{"value": "LUN-VEN 8.30-19; SAB 9-12.30", "label": "Standard"}, {"value": "24X7 (NUMERO REPERIBILITA'' 349.4275.617)", "label": "24x7"}], "default": "LUN-VEN 8.30-19; SAB 9-12.30", "col": 5}]','<p>Soluzione virtuale per ospitare i tuoi sistemi in un ambiente cloud dedicato, scalabile e costantemente monitorato.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>CPU:</strong> {{ cpu }}</p>
<p><strong>RAM:</strong> {{ ram }} GB</p>
<p><strong>Storage:</strong> {{ disco }} {{ disco_unit }}</p>
<p><strong>Banda:</strong> {{ banda }} {{ banda_unit }}</p>
<p><strong>IP assegnati:</strong> {{ ip }}</p>
<p><strong>Assistenza promocare:</strong> {{ assistenza }}</p>
<p><strong>Portale IaaS:</strong> https://cloud.opiquad.it:9443</p>
<p><strong>Username:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p>Per l''attivazione della licenza Windows contattaci tramite i canali di supporto elencati in fondo a questa email, una volta che la VM sarà online.<br>Ci collegheremo e installeremo la KEY di attivazione Windows.</p>
<p>Per configurare e gestire la tua VM, consulta la guida operativa: <a href="https://www.opiquad.it/wp-content/uploads/2026/03/D-SEC-82.-Guida-operativa-Green-Cloud-eng.pdf">https://www.opiquad.it/wp-content/uploads/2026/03/D-SEC-82.-Guida-operativa-Green-Cloud-eng.pdf</a></p>
<p>Maggiori informazioni sul nostro Data Center? Visita il nuovo sito a questo link <a href="https://www.opiquad.it/op-connect/proteggere/data-center/">https://www.opiquad.it/op-connect/proteggere/data-center/</a></p>',NULL,NULL,NULL,0,9,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-11','Posta Elettronica Certificata',0,'standard','POSTA ELETTRONICA CERTIFICATA','[{"name": "pec", "label": "Email certificata", "type": "email", "required": true, "placeholder": "pec@promopec.it", "col": 5}, {"name": "userid", "label": "User ID", "type": "text", "required": true, "col": 3}, {"name": "email-contatto", "label": "Email di contatto cliente", "type": "email", "required": true, "col": 5}, {"name": "codice-attivazione", "label": "Codice di attivazione", "type": "text", "required": true, "col": 3}, {"name": "nome", "label": "Nome", "type": "text", "required": true, "col": 4}, {"name": "cognome", "label": "Cognome", "type": "text", "required": true, "col": 4}, {"name": "codice-fiscale", "label": "Codice fiscale", "type": "text", "required": true, "col": 5}, {"name": "partita-iva", "label": "Legale rappresentante dell''impresa", "type": "text", "col": 5}]','<p>Servizio di Posta Elettronica Certificata (PEC) per comunicazioni ufficiali con valore legale e tracciabilità garantita.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Email Certificata: {{ pec }}</strong></p>
<p><strong>Userid: {{ userid }}</strong></p>
<p>Email contatto cliente: {{ email_contatto }}</p>
<p>Codice attivazione: {{ codice_attivazione }}</p>
<p>Nome: {{ nome }}</p>
<p>Cognome: {{ cognome }}</p>
<p>Codice fiscale: {{ codice_fiscale }}</p>
{% if partita_iva %}<p>Legale rappresentante dell''impresa: {{ partita_iva }}</p>{% endif %}
<p><b>Webmail e configurazione funzionalità aggiuntive:</b> <a href="http://webmail.promopec.it">http://webmail.promopec.it</a> o <a href="https://legalmail.infocert.it">https://legalmail.infocert.it</a></p>
<p>Per rendere operativa la Posta Elettronica Certificata, è necessario <b>seguire le istruzioni che verranno inviate via email da InfoCert</b> (mittente: no-reply@infocert.it).<br>
L’email viene inviata automaticamente e può arrivare entro 24–48 ore dall’attivazione del servizio.</p>
<p>È inoltre possibile attivare la funzionalità di archivio di sicurezza, che consente di salvare la posta online, accedendo alla sezione “Opzioni” → “Archivio di Sicurezza” nella webmail.</p>
<p><b>Dati per la configurazione del client di posta:</b><br>
La Posta Elettronica Certificata può essere configurata su Microsoft Outlook 5.50 o su altri client di posta con caratteristiche equivalenti o superiori.<br>
Per la configurazione, puoi consultare la guida dedicata: <a href="https://www.opiquad.it/area-clienti/promo-pec/">https://www.opiquad.it/area-clienti/promo-pec/</a></p>
<p>• <b>tipo di server</b>: POP3 / IMAP<br>
• <b>server di posta in arrivo</b>: mbox.cert.legalmail.it<br>
• <b>server di posta in uscita</b>: sendm.cert.legalmail.it<br>
• <b>autenticazione</b>: per l’invio della posta è richiesta l’autenticazione al server di posta in uscita, abilitando l’apposito parametro<br>
• <b>connessione in ingresso</b>: il server di posta in arrivo utilizza una connessione protetta tramite POP3S (porta 995) oppure IMAPS (porta 993)<br>
• <b>connessione in uscita</b>: per l’invio dei messaggi è necessario utilizzare una connessione sicura SSL/TLS, tramite SMTP STARTTLS (porta 25) oppure SMTPS (porta 465), in base al client di posta utilizzato</p>
<p>Per ulteriori informazioni sul servizio PEC e sulle funzionalità disponibili, puoi consultare la documentazione ufficiale del fornitore InfoCert al seguente link: <b><a href="https://www.infocert.it/documentazione">https://www.infocert.it/documentazione</a></b></p>',NULL,NULL,NULL,0,10,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-12','Assistenza Promocare',0,'standard','ASSISTENZA PROMOCARE','[{"name": "assistenza", "label": "Tipo di assistenza", "type": "select", "required": true, "default": "STANDARD", "col": 4, "options": [{"value": "STANDARD", "label": "Standard"}, {"value": "24x7", "label": "24x7"}]}]','<p>Servizio di assistenza tecnica dedicato per la gestione e il supporto continuo dei tuoi servizi.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
{% if assistenza == ''24x7'' %}<p><strong>Tipo di assistenza:</strong> 24x7</p>
<p>Il servizio Promocare offre assistenza 24 ore su 24, 7 giorni su 7.<br>Numero di reperibilità: 349 427 5617</p>
{% else %}<p><strong>Tipo di assistenza:</strong> Standard</p>
<p>Servizio di assistenza disponibile Lunedì–Venerdì 8:30–19:00 | Sabato 9:00–12:30</p>{% endif %}',NULL,NULL,NULL,0,11,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-13','Certificato SSL',0,'standard','CERTIFICATO SSL','[{"name": "dominio", "label": "Nome comune del certificato", "type": "text", "required": true, "placeholder": "www.example.com", "col": 6}]','<p>Certificato di sicurezza SSL per la protezione dei dati e la navigazione sicura sul tuo sito.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Risorsa:</strong> https://{{ dominio }}/</p>',NULL,NULL,NULL,0,12,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-14','Dominio',0,'standard','DOMINIO','[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}]','<p>Attivazione del dominio <strong>{{ dominio }}</strong> e dei servizi DNS ad esso connessi.</p>
<p>Richiedi l''accesso all''area dedicata https://my.opiquad.it per poter gestire in autonomia i DNS del tuo dominio.</p>',NULL,NULL,NULL,0,13,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-15','Dark Web Monitoring',0,'standard',NULL,'[{"name": "licenze", "label": "Numero licenze", "type": "number", "required": true, "min": 1, "col": 3}]','<p>Sistema di monitoraggio proattivo per la protezione dei dati e delle informazioni sensibili online.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>',NULL,NULL,NULL,0,14,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-16','Mail Archiving',0,'standard',NULL,'[{"name": "dominio", "label": "Dominio", "type": "text", "required": true, "col": 5}, {"name": "amministratore", "label": "Email amministratore", "type": "email", "required": true, "col": 5}, {"name": "licenze", "label": "Numero licenze", "type": "number", "required": true, "min": 1, "col": 3}]','<p>Archivio sicuro e accessibile per tutte le email aziendali, conforme al GDPR e sempre disponibile per il recupero.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Email amministratore:</strong> {{ amministratore }}</p>
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>',NULL,NULL,NULL,0,15,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-17','RMM',0,'standard',NULL,'[{"name": "licenze", "label": "Numero licenze", "type": "number", "required": true, "min": 1, "col": 3}]','<p>Soluzione per il controllo remoto e la manutenzione proattiva dei dispositivi aziendali, con interventi automatizzati e reportistica avanzata.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>',NULL,NULL,NULL,0,16,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('s-18','EDR',0,'standard',NULL,'[{"name": "licenze", "label": "Numero licenze", "type": "number", "required": true, "min": 1, "col": 3}]','<p>Piattaforma di sicurezza avanzata che integra analisi comportamentale e risposta automatica alle minacce informatiche in tempo reale.</p>
<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>',NULL,NULL,NULL,0,17,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-1','Comunicazione libera',0,'exclusive',NULL,'[{"name": "oggetto", "label": "Oggetto dell''email", "type": "text", "required": true, "col": 6}, {"name": "corpo", "label": "Testo dell''email", "type": "textarea", "required": true, "col": 12, "placeholder": "Come da telefonata intercorsa\u2026"}, {"name": "allegati", "label": "Allegati", "type": "file", "col": 12, "help": "I file vengono caricati su Nextcloud e il cliente riceve un link valido un anno."}]','<p>{{ corpo | nl2br }}<br></p>','{{ oggetto }}','Gentile Cliente,<br>Ti ringraziamo per averci scelto.','Nel caso avessi bisogno di ricontattarci, di seguito trovi i nostri canali di supporto:<br>',1,18,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-2','Trasferimento dominio',0,'exclusive',NULL,'[{"name": "select", "label": "Fase del trasferimento", "type": "select", "required": true, "col": 5, "options": [{"value": "avvio", "label": "Avvio trasferimento"}, {"value": "conclusione", "label": "Conclusione trasferimento"}]}, {"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "example.com", "col": 5}]','{% if select == ''avvio'' %}
<p>Iniziamo oggi la procedura di cambio maintainer del dominio <strong>{{ dominio }}</strong>.<br>
Sarà contattato dalla nostra divisione domini nel caso necessitassero ulteriori informazioni.<br>
Entro {{ 2 if dominio.lower().endswith(''.it'') else 7 }} giorni il dominio sarà attivo a tutti gli effetti presso Opiquad SPA. Le sarà inviata conferma via email.</p>
{% else %}
<p>con la presente Ti confermiamo che il trasferimento del dominio in oggetto è avvenuto con successo. Consegue l’attivazione dei servizi DNS ad esso connessi.<br><br>
Per la gestione dei DNS e il codice auth-info accedere a https://my.opiquad.it oppure inviare email a support-csi@opiquad.it.</p>
{% endif %}','{% if select == ''avvio'' %}Conferma avvio trasferimento - {{ dominio }}{% else %}Conferma conclusione trasferimento - {{ dominio }}{% endif %}','Gentile Cliente,<br>Ti ringraziamo per averci scelto.',NULL,0,19,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-3','Certificato SSL: rilascio o rinnovo',0,'exclusive','CERTIFICATO SSL','[{"name": "select", "label": "Operazione", "type": "select", "required": true, "col": 5, "options": [{"value": "rilascio", "label": "Rilascio SSL"}, {"value": "rinnovo", "label": "Rinnovo SSL"}]}, {"name": "dominio", "label": "Dominio", "type": "text", "required": true, "placeholder": "www.example.com", "col": 5}, {"name": "data", "label": "Scadenza SSL", "type": "date", "required": true, "col": 4, "show_if": {"field": "select", "equals": "rinnovo"}}, {"name": "dcv", "label": "DCV fornito dal provider SSL", "type": "textarea", "required": true, "col": 8, "placeholder": "CNAME\u2026 / CONTACT EMAIL\u2026 / FILE PATH\u2026", "show_if": {"field": "select", "equals": "rinnovo"}}, {"name": "allegati", "label": "Allegati", "type": "file", "col": 12, "help": "I file vengono caricati su Nextcloud e il cliente riceve un link valido un anno.", "show_if": {"field": "select", "equals": "rilascio"}}]','{% if select == ''rilascio'' %}
<p>Il certificato SSL relativo a https://{{ dominio }}/ è stato rilasciato ed è disponibile al link riportato in questa email.</p>
<p><strong>NB: Il certificato SSL è un dato sensibile, assicurati di condividerlo solamente con le persone che devono operare con esso.</strong></p>
{% else %}
<p>In previsione della scadenza del certificato SSL per il dominio {{ dominio }}, vi chiediamo di inserire il seguente record all’interno della corrispondente zona DNS, in questo modo sarà possibile rilasciare il nuovo certificato.<br>
Se dovesse ignorare questo passaggio, dal giorno {{ data | data_it }} il sito risulterà non sicuro.</p>
<br>
<p>{{ dcv | nl2br }}</p>
{% endif %}',NULL,'Gentile Cliente,<br>Ti ringraziamo per averci scelto.',NULL,0,20,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-4','Comunicazione nuova password',0,'exclusive','NUOVA PASSWORD','[{"name": "password", "label": "Nuova password", "type": "text", "required": true, "col": 5}]','<p>Come richiesto, di seguito è riportata la nuova password del servizio da te indicato. Per motivi di sicurezza ti consigliamo di salvare la password ed eliminare questa email.</p>
<p><strong>Password:</strong> {{ password }}</p>','Comunicazione nuova password','Gentile Cliente,<br>Ti ringraziamo per averci scelto.',NULL,1,21,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-5','Report MSP mensile',0,'exclusive',NULL,'[{"name": "oggetto", "label": "Oggetto dell''email", "type": "text", "required": true, "col": 6, "default": "Report MSP {{ mese_precedente }} {{ anno_mese_precedente }} - analisi e aggiornamenti"}, {"name": "allegati", "label": "Allegati", "type": "file", "col": 12, "help": "I file vengono caricati su Nextcloud e il cliente riceve un link valido un anno."}]','<p>È disponibile il Report MSP di {{ mese_precedente }} {{ anno_mese_precedente }}, che include l’analisi dettagliata sullo stato dei dispositivi monitorati, eventuali minacce rilevate e gli interventi eseguiti nel mese.</p>
<p>Il nostro team effettua un monitoraggio continuo per garantire la sicurezza e la continuità operativa dei tuoi sistemi.</p>','{{ oggetto }}','Gentile Cliente,<br>Ti ringraziamo per averci scelto.',NULL,1,22,1,'2026-12-18 09:27:28',NULL);
INSERT INTO "services" VALUES('e-6','OpiCare patching VM',0,'exclusive','OPICARE PATCHING','[{"name": "assistenza", "label": "Tipo di assistenza", "type": "select", "required": true, "default": "standard", "col": 4, "options": [{"value": "standard", "label": "Standard"}, {"value": "h24", "label": "H24"}]}, {"name": "data", "label": "Data dell''intervento", "type": "date", "required": true, "col": 4}, {"name": "vm", "label": "Macchine virtuali da aggiornare", "type": "textarea", "required": true, "col": 8, "placeholder": "Una VM per riga\u2026"}]','<p>Servizio di aggiornamento trimestrale delle macchine virtuali (VM) volto a garantire sicurezza e stabilità dell’infrastruttura.</p>
<p>L’aggiornamento è previsto in data {{ data | data_it }}.<br>
Per procedere, è richiesta conferma scritta rispondendo direttamente a questa email.</p>
{% if assistenza == ''h24'' %}<p>L’intervento potrà essere eseguito, a vostra scelta, nella fascia oraria 07:30–22:30, dal lunedì alla domenica. Si segnala che durante l’attività è previsto lo spegnimento del server.</p>
{% else %}<p>L’intervento potrà essere eseguito a vostra scelta nelle seguenti fasce orarie: lunedì–venerdì 08:30–19:00 oppure sabato 09:00–12:30. Si segnala che durante l’attività è previsto lo spegnimento del server.</p>{% endif %}
<p>Il servizio prevede esclusivamente l’esecuzione degli aggiornamenti e l’eventuale riavvio delle macchine. Le verifiche applicative e funzionali successive all’intervento rimangono a vostro carico.</p>
<p>Di seguito le macchine che saranno soggette all’aggiornamento:<br>{{ vm | nl2br }}</p>','Comunicazione intervento patching VM','Gentile Cliente,<br>Ti ringraziamo per averci scelto.',NULL,1,23,1,'2026-12-18 09:27:28',NULL);
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255), 
	role VARCHAR(50) NOT NULL, 
	permissions JSON, 
	sso_user BOOLEAN NOT NULL, 
	is_active BOOLEAN DEFAULT '1' NOT NULL, 
	last_login_at DATETIME, 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);
INSERT INTO "users" VALUES(1,'admin','$2b$12$vLlR495Yvh5oRZmbvDTi..yeKphzEHPOd.71o8NR4H49Xu8fxiFcy','admin','[]',0,1,'2026-12-18 10:03:30.314212','2026-12-18 09:27:28');
INSERT INTO "users" VALUES(2,'giulia.verdi@opiquad.it',NULL,'user','["mailwriter.use", "dashboard.view", "magazzino.manage_products"]',1,1,NULL,'2026-12-18 09:40:00');
CREATE TABLE warranty_types (
	id INTEGER NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	description TEXT, 
	duration_months INTEGER NOT NULL, 
	provider VARCHAR(255), 
	created_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);
INSERT INTO "warranty_types" VALUES(1,'FortiCare 12 mesi',NULL,12,'Fortinet','2026-12-18 09:27:28');
CREATE INDEX ix_app_logs_level ON app_logs (level);
CREATE INDEX ix_app_logs_timestamp ON app_logs (timestamp);
CREATE INDEX ix_app_logs_channel ON app_logs (channel);
CREATE INDEX ix_magazzino_logs_action ON magazzino_logs (action);
CREATE INDEX ix_magazzino_logs_user_id ON magazzino_logs (user_id);
CREATE INDEX ix_products_status ON products (status);
COMMIT;
