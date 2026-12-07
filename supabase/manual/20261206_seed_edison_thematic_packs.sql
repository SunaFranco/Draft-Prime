-- =============================================================================
-- SEED IDEMPOTENTE: Sobres Temáticos para el Edison Cube en Supabase
-- Requiere haber ejecutado supabase/migrations/202612060001_cube_thematic_packs.sql
-- =============================================================================

DO $$
DECLARE
    v_cube_id uuid;
    v_pack_id uuid;
BEGIN
    SELECT id INTO v_cube_id FROM public.cubes WHERE title = 'Edison Cube' LIMIT 1;
    IF v_cube_id IS NULL THEN
        RAISE EXCEPTION 'No se encontró el cubo Edison Cube en public.cubes';
    END IF;

    -- Sobre 1: Furia Salvaje (38 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'furia-salvaje', 'Furia Salvaje', 'Sables-X + Bestias Gladiador: enjambre de Bestias/Guerreros-Bestia, Rescue Cat y control en Battle Phase.', 'Gladiator Beast Gyzarus', '#d97706', 1)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'X-Saber Airbellum'),
        (v_pack_id, 'X-Saber Pashuul'),
        (v_pack_id, 'X-Saber Urbellum'),
        (v_pack_id, 'X-Saber Wayne'),
        (v_pack_id, 'XX-Saber Boggart Knight'),
        (v_pack_id, 'XX-Saber Darksoul'),
        (v_pack_id, 'XX-Saber Emmersblade'),
        (v_pack_id, 'XX-Saber Faultroll'),
        (v_pack_id, 'XX-Saber Fulhelmknight'),
        (v_pack_id, 'XX-Saber Gottoms'),
        (v_pack_id, 'XX-Saber Hyunlei'),
        (v_pack_id, 'XX-Saber Ragigura'),
        (v_pack_id, 'Gladiator Beast Bestiari'),
        (v_pack_id, 'Gladiator Beast Essedarii'),
        (v_pack_id, 'Gladiator Beast Gyzarus'),
        (v_pack_id, 'Gladiator Beast Heraklinos'),
        (v_pack_id, 'Gladiator Beast Hoplomus'),
        (v_pack_id, 'Gladiator Beast Laquari'),
        (v_pack_id, 'Gladiator Beast Murmillo'),
        (v_pack_id, 'Gladiator Beast Samnite'),
        (v_pack_id, 'Gladiator Beast Secutor'),
        (v_pack_id, 'Gladiator Beast War Chariot'),
        (v_pack_id, 'Gladiator Proving Ground'),
        (v_pack_id, 'Test Tiger'),
        (v_pack_id, 'Rescue Cat'),
        (v_pack_id, 'Super-Nimble Mega Hamster'),
        (v_pack_id, 'Giant Rat'),
        (v_pack_id, 'Ape Fighter'),
        (v_pack_id, 'Des Koala'),
        (v_pack_id, 'Manticore of Darkness'),
        (v_pack_id, 'Waboku'),
        (v_pack_id, 'Elemental HERO Prisma'),
        (v_pack_id, 'Koa''ki Meiru Bergzak'),
        (v_pack_id, 'The Warrior Returning Alive'),
        (v_pack_id, 'Reinforcement of the Army'),
        (v_pack_id, 'Goyo Guardian'),
        (v_pack_id, 'Book of Moon'),
        (v_pack_id, 'Shrink');

    -- Sobre 2: Marea Heroica (42 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'marea-heroica', 'Marea Heroica', 'HÉROES + Agua/Diva + Ninjas: combos de Diva HERO hacia Absolute Zero, Miracle Fusion y búsqueda de Guerreros.', 'Elemental HERO Absolute Zero', '#0284c7', 2)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Elemental HERO Absolute Zero'),
        (v_pack_id, 'Elemental HERO Escuridao'),
        (v_pack_id, 'Elemental HERO Gaia'),
        (v_pack_id, 'Elemental HERO Great Tornado'),
        (v_pack_id, 'Elemental HERO Ice Edge'),
        (v_pack_id, 'Elemental HERO Neos Alius'),
        (v_pack_id, 'Elemental HERO Ocean'),
        (v_pack_id, 'Elemental HERO Prisma'),
        (v_pack_id, 'Elemental HERO Stratos'),
        (v_pack_id, 'Elemental HERO Wildheart'),
        (v_pack_id, 'Destiny HERO - Dasher'),
        (v_pack_id, 'Destiny HERO - Diamond Dude'),
        (v_pack_id, 'Destiny HERO - Malicious'),
        (v_pack_id, 'Destiny HERO - Plasma'),
        (v_pack_id, 'Evil HERO Infernal Prodigy'),
        (v_pack_id, 'Miracle Fusion'),
        (v_pack_id, 'Future Fusion'),
        (v_pack_id, 'Skyscraper'),
        (v_pack_id, 'Skyscraper 2 - Hero City'),
        (v_pack_id, 'Deep Sea Diva'),
        (v_pack_id, 'Spined Gillman'),
        (v_pack_id, 'Mermaid Archer'),
        (v_pack_id, 'Abyss Soldier'),
        (v_pack_id, 'Mother Grizzly'),
        (v_pack_id, 'Snowman Eater'),
        (v_pack_id, 'Treeborn Frog'),
        (v_pack_id, 'Sinister Serpent'),
        (v_pack_id, 'Brionac, Dragon of the Ice Barrier'),
        (v_pack_id, 'Genex Undine'),
        (v_pack_id, 'Ninja Grandmaster Hanzo'),
        (v_pack_id, 'Ninja Grandmaster Sasuke'),
        (v_pack_id, 'Masked Ninja Ebisu'),
        (v_pack_id, 'Upstart Golden Ninja'),
        (v_pack_id, 'Strike Ninja'),
        (v_pack_id, 'Ninjitsu Art of Transformation'),
        (v_pack_id, 'Ninjitsu Art of Super-Transformation'),
        (v_pack_id, 'Reinforcement of the Army'),
        (v_pack_id, 'The Warrior Returning Alive'),
        (v_pack_id, 'Exiled Force'),
        (v_pack_id, 'D.D. Warrior Lady'),
        (v_pack_id, 'Neo-Spacian Grand Mole'),
        (v_pack_id, 'White Night Dragon');

    -- Sobre 3: Sombra & Ultratumba (46 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'sombra-ultratumba', 'Sombra & Ultratumba', 'Alas Negras + Zombis: motores de OSCURIDAD, cementerio explosivo y Synchros de tempo.', 'Blackwing Armor Master', '#7c3aed', 3)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Black Whirlwind'),
        (v_pack_id, 'Blackwing - Blizzard the Far North'),
        (v_pack_id, 'Blackwing - Bora the Spear'),
        (v_pack_id, 'Blackwing - Elphin the Raven'),
        (v_pack_id, 'Blackwing - Gale the Whirlwind'),
        (v_pack_id, 'Blackwing - Kalut the Moon Shadow'),
        (v_pack_id, 'Blackwing - Kris the Crack of Dawn'),
        (v_pack_id, 'Blackwing - Shura the Blue Flame'),
        (v_pack_id, 'Blackwing - Silverwind the Ascendant'),
        (v_pack_id, 'Blackwing - Sirocco the Dawn'),
        (v_pack_id, 'Blackwing - Vayu the Emblem of Honor'),
        (v_pack_id, 'Blackwing - Zephyros the Elite'),
        (v_pack_id, 'Blackwing Armed Wing'),
        (v_pack_id, 'Blackwing Armor Master'),
        (v_pack_id, 'Icarus Attack'),
        (v_pack_id, 'Dark Simorgh'),
        (v_pack_id, 'Mist Valley Falcon'),
        (v_pack_id, 'Mist Valley Soldier'),
        (v_pack_id, 'Book of Life'),
        (v_pack_id, 'Doomkaiser Dragon'),
        (v_pack_id, 'Goblin Zombie'),
        (v_pack_id, 'Il Blud'),
        (v_pack_id, 'Malevolent Mech - Goku En'),
        (v_pack_id, 'Paladin of the Cursed Dragon'),
        (v_pack_id, 'Plaguespreader Zombie'),
        (v_pack_id, 'Pyramid Turtle'),
        (v_pack_id, 'Red-Eyes Zombie Dragon'),
        (v_pack_id, 'Revived King Ha Des'),
        (v_pack_id, 'Ryu Kokki'),
        (v_pack_id, 'Vampire Lord'),
        (v_pack_id, 'Zombie Master'),
        (v_pack_id, 'Zombie World'),
        (v_pack_id, 'Allure of Darkness'),
        (v_pack_id, 'Armageddon Knight'),
        (v_pack_id, 'Dark Armed Dragon'),
        (v_pack_id, 'Dark End Dragon'),
        (v_pack_id, 'Dark Grepher'),
        (v_pack_id, 'Dark Nephthys'),
        (v_pack_id, 'Mystic Tomato'),
        (v_pack_id, 'Foolish Burial'),
        (v_pack_id, 'Phantom of Chaos'),
        (v_pack_id, 'The Dark Creator'),
        (v_pack_id, 'Sangan'),
        (v_pack_id, 'Witch of the Black Forest'),
        (v_pack_id, 'Sphere of Chaos'),
        (v_pack_id, 'Doomcaliber Knight');

    -- Sobre 4: Juicio del Caos (45 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'juicio-del-caos', 'Juicio del Caos', 'Luminosos + Monarcas + Caos: milleo, invocación por tributo y payoffs de Luz/Oscuridad.', 'Judgment Dragon', '#eab308', 4)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Celestia, Lightsworn Angel'),
        (v_pack_id, 'Charge of the Light Brigade'),
        (v_pack_id, 'Ehren, Lightsworn Monk'),
        (v_pack_id, 'Jain, Lightsworn Paladin'),
        (v_pack_id, 'Judgment Dragon'),
        (v_pack_id, 'Lumina, Lightsworn Summoner'),
        (v_pack_id, 'Lyla, Lightsworn Sorceress'),
        (v_pack_id, 'Raiden, Hand of the Lightsworn'),
        (v_pack_id, 'Ryko, Lightsworn Hunter'),
        (v_pack_id, 'Solar Recharge'),
        (v_pack_id, 'Wulf, Lightsworn Beast'),
        (v_pack_id, 'Honest'),
        (v_pack_id, 'Necro Gardna'),
        (v_pack_id, 'Chaos Sorcerer'),
        (v_pack_id, 'Dimensional Alchemist'),
        (v_pack_id, 'Shining Angel'),
        (v_pack_id, 'Soul of Purity and Light'),
        (v_pack_id, 'D.D. Warrior Lady'),
        (v_pack_id, 'D.D. Crow'),
        (v_pack_id, 'D.D.R. - Different Dimension Reincarnation'),
        (v_pack_id, 'Bazoo the Soul-Eater'),
        (v_pack_id, 'Soul Release'),
        (v_pack_id, 'Thunder King Rai-Oh'),
        (v_pack_id, 'Fossil Dyna Pachycephalo'),
        (v_pack_id, 'Caius the Shadow Monarch'),
        (v_pack_id, 'Raiza the Storm Monarch'),
        (v_pack_id, 'Mobius the Frost Monarch'),
        (v_pack_id, 'Thestalos the Firestorm Monarch'),
        (v_pack_id, 'Granmarg the Rock Monarch'),
        (v_pack_id, 'Kuraz the Light Monarch'),
        (v_pack_id, 'Battle Fader'),
        (v_pack_id, 'Tragoedia'),
        (v_pack_id, 'Treeborn Frog'),
        (v_pack_id, 'Dark Dust Spirit'),
        (v_pack_id, 'Mausoleum of the Emperor'),
        (v_pack_id, 'Prime Material Dragon'),
        (v_pack_id, 'Scapegoat'),
        (v_pack_id, 'Enemy Controller'),
        (v_pack_id, 'Brain Control'),
        (v_pack_id, 'Card Trooper'),
        (v_pack_id, 'Magical Merchant'),
        (v_pack_id, 'Monster Reincarnation'),
        (v_pack_id, 'Ancient Sacred Wyvern'),
        (v_pack_id, 'Avenging Knight Parshath'),
        (v_pack_id, 'Evilswarm Mandragora');

    -- Sobre 5: Forja de Sincronía (49 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'forja-de-sincronia', 'Forja de Sincronía', 'Plantas/Quickdraw + Fuego (Flamvell & Volcánicos): motores Synchro, Rekindling y descarte de valor.', 'Black Rose Dragon', '#dc2626', 5)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Dandylion'),
        (v_pack_id, 'Lonefire Blossom'),
        (v_pack_id, 'Tytannial, Princess of Camellias'),
        (v_pack_id, 'Spore'),
        (v_pack_id, 'Botanical Girl'),
        (v_pack_id, 'Botanical Lion'),
        (v_pack_id, 'Cactus Bouncer'),
        (v_pack_id, 'Cherry Inmato'),
        (v_pack_id, 'Gigaplant'),
        (v_pack_id, 'Koa''ki Meiru Gravirose'),
        (v_pack_id, 'Miracle Fertilizer'),
        (v_pack_id, 'Super Solar Nutrient'),
        (v_pack_id, 'Black Garden'),
        (v_pack_id, 'Naturia Cherries'),
        (v_pack_id, 'Naturia Cosmobeet'),
        (v_pack_id, 'Black Rose Dragon'),
        (v_pack_id, 'Debris Dragon'),
        (v_pack_id, 'Quickdraw Synchron'),
        (v_pack_id, 'Junk Synchron'),
        (v_pack_id, 'Unknown Synchron'),
        (v_pack_id, 'Tuning'),
        (v_pack_id, 'Drill Warrior'),
        (v_pack_id, 'Junk Archer'),
        (v_pack_id, 'Junk Warrior'),
        (v_pack_id, 'Nitro Warrior'),
        (v_pack_id, 'Crane Crane'),
        (v_pack_id, 'Card Trooper'),
        (v_pack_id, 'Eccentric Boy'),
        (v_pack_id, 'Pilica, Descendant of Gusto'),
        (v_pack_id, 'Flying Kamakiri #1'),
        (v_pack_id, 'Ancient Forest'),
        (v_pack_id, 'Ancient Fairy Dragon'),
        (v_pack_id, 'Flamvell Archer'),
        (v_pack_id, 'Flamvell Baby'),
        (v_pack_id, 'Flamvell Firedog'),
        (v_pack_id, 'Flamvell Magician'),
        (v_pack_id, 'Flamvell Poun'),
        (v_pack_id, 'Flamvell Uruquizas'),
        (v_pack_id, 'Rekindling'),
        (v_pack_id, 'Blaze Accelerator'),
        (v_pack_id, 'Volcanic Queen'),
        (v_pack_id, 'Volcanic Rocket'),
        (v_pack_id, 'Volcanic Shell'),
        (v_pack_id, 'UFO Turtle'),
        (v_pack_id, 'Lava Golem'),
        (v_pack_id, 'Sacred Phoenix of Nephthys'),
        (v_pack_id, 'Hand of Nephthys'),
        (v_pack_id, 'Pot of Avarice'),
        (v_pack_id, 'Limit Reverse');

    -- Sobre 6: Circuito Psíquico (45 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'circuito-psiquico', 'Circuito Psíquico', 'Psíquicos + Máquinas/Genex: Emergency Teleport, Machina Fortress, Black Salvo y Synchros tech.', 'Machina Fortress', '#0d9488', 6)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Emergency Teleport'),
        (v_pack_id, 'Esper Girl'),
        (v_pack_id, 'Doctor Cranium'),
        (v_pack_id, 'Destructotron'),
        (v_pack_id, 'Hushed Psychic Cleric'),
        (v_pack_id, 'Hyper Psychic Blaster'),
        (v_pack_id, 'Krebons'),
        (v_pack_id, 'Magical Android'),
        (v_pack_id, 'Mind Master'),
        (v_pack_id, 'Overdrive Teleporter'),
        (v_pack_id, 'Psychic Commander'),
        (v_pack_id, 'Psychic Jumper'),
        (v_pack_id, 'Psychic Lifetrancer'),
        (v_pack_id, 'Psychic Nightmare'),
        (v_pack_id, 'Psychic Overload'),
        (v_pack_id, 'Psychic Snail'),
        (v_pack_id, 'Psychokinesis'),
        (v_pack_id, 'Serene Psychic Witch'),
        (v_pack_id, 'Silent Psychic Wizard'),
        (v_pack_id, 'Telekinetic Power Well'),
        (v_pack_id, 'Thought Ruler Archfiend'),
        (v_pack_id, 'HTS Psyhemuth'),
        (v_pack_id, 'Machina Fortress'),
        (v_pack_id, 'Machina Gearframe'),
        (v_pack_id, 'Machina Peacekeeper'),
        (v_pack_id, 'Cyber Dragon'),
        (v_pack_id, 'Cyber Eltanin'),
        (v_pack_id, 'Cyber Valley'),
        (v_pack_id, 'Chimeratech Fortress Dragon'),
        (v_pack_id, 'Black Salvo'),
        (v_pack_id, 'Dekoichi the Battlechanted Locomotive'),
        (v_pack_id, 'Blowback Dragon'),
        (v_pack_id, 'Jinzo'),
        (v_pack_id, 'Ancient Gear Beast'),
        (v_pack_id, 'Limiter Removal'),
        (v_pack_id, 'Koa''ki Meiru Powerhand'),
        (v_pack_id, 'Karakuri Ninja mdl 339 "Sazank"'),
        (v_pack_id, 'Power Tool Dragon'),
        (v_pack_id, 'Genex Ally Birdman'),
        (v_pack_id, 'Genex Ally Crusher'),
        (v_pack_id, 'Genex Ally Duradark'),
        (v_pack_id, 'Genex Controller'),
        (v_pack_id, 'Genex Neutron'),
        (v_pack_id, 'Genex Undine'),
        (v_pack_id, 'Gigantes');

    -- Sobre 7: Arcano & Invasión (48 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'arcano-invasion', 'Arcano & Invasión', 'Magos/Cuidadores de Tumbas + Alienígenas/Reptiles: control de campo, contadores y trampas clave.', 'Cosmic Fortress Gol''gar', '#059669', 7)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Gravekeeper''s Assailant'),
        (v_pack_id, 'Gravekeeper''s Commandant'),
        (v_pack_id, 'Gravekeeper''s Descendant'),
        (v_pack_id, 'Gravekeeper''s Guard'),
        (v_pack_id, 'Gravekeeper''s Recruiter'),
        (v_pack_id, 'Gravekeeper''s Spy'),
        (v_pack_id, 'Necrovalley'),
        (v_pack_id, 'Apprentice Magician'),
        (v_pack_id, 'Arcanite Magician'),
        (v_pack_id, 'Breaker the Magical Warrior'),
        (v_pack_id, 'Chaos Command Magician'),
        (v_pack_id, 'Crystal Seer'),
        (v_pack_id, 'Dark Magician of Chaos'),
        (v_pack_id, 'Dark Renewal'),
        (v_pack_id, 'Kycoo the Ghost Destroyer'),
        (v_pack_id, 'Magic Gate of Miracles'),
        (v_pack_id, 'Magical Dimension'),
        (v_pack_id, 'Magical Exemplar'),
        (v_pack_id, 'Magician of Faith'),
        (v_pack_id, 'Magician''s Circle'),
        (v_pack_id, 'Night''s End Sorcerer'),
        (v_pack_id, 'Old Vindictive Magician'),
        (v_pack_id, 'Summoner Monk'),
        (v_pack_id, 'Tempest Magician'),
        (v_pack_id, 'Tsukuyomi'),
        (v_pack_id, 'Wonder Wand'),
        (v_pack_id, 'Mask of Darkness'),
        (v_pack_id, 'Night Assailant'),
        (v_pack_id, 'Terraforming'),
        (v_pack_id, '"A" Cell Recombination Device'),
        (v_pack_id, 'Alien Ammonite'),
        (v_pack_id, 'Alien Brain'),
        (v_pack_id, 'Alien Dog'),
        (v_pack_id, 'Alien Grey'),
        (v_pack_id, 'Alien Overlord'),
        (v_pack_id, 'Alien Shocktrooper'),
        (v_pack_id, 'Alien Stealthbuster'),
        (v_pack_id, 'Alien Telepath'),
        (v_pack_id, 'Alien Warrior'),
        (v_pack_id, 'Code A Ancient Ruins'),
        (v_pack_id, 'Cosmic Fortress Gol''gar'),
        (v_pack_id, 'Planet Pollutant Virus'),
        (v_pack_id, 'Damage = Reptile'),
        (v_pack_id, 'Evil Dragon Ananta'),
        (v_pack_id, 'Gale Lizard'),
        (v_pack_id, 'Offering to the Snake Deity'),
        (v_pack_id, 'Oshaleon'),
        (v_pack_id, 'Skelesaurus');

    -- Sobre 8: Arsenal Edison (63 cartas únicas)
    INSERT INTO public.cube_packs (cube_id, slug, name, description, cover_card, accent_color, sort_order)
    VALUES (v_cube_id, 'arsenal-edison', 'Arsenal Edison', 'Extra Deck Genérico + Staples: Synchros universales, removal y trampas esenciales para cerrar tu mazo.', 'Stardust Dragon', '#4f46e5', 8)
    ON CONFLICT (cube_id, slug) DO UPDATE SET
        name = EXCLUDED.name,
        description = EXCLUDED.description,
        cover_card = EXCLUDED.cover_card,
        accent_color = EXCLUDED.accent_color,
        sort_order = EXCLUDED.sort_order
    RETURNING id INTO v_pack_id;

    DELETE FROM public.cube_pack_cards WHERE pack_id = v_pack_id;
    INSERT INTO public.cube_pack_cards (pack_id, card_name) VALUES
        (v_pack_id, 'Ally of Justice Catastor'),
        (v_pack_id, 'Stardust Dragon'),
        (v_pack_id, 'Black Rose Dragon'),
        (v_pack_id, 'Colossal Fighter'),
        (v_pack_id, 'Gaia Knight, the Force of Earth'),
        (v_pack_id, 'Red Dragon Archfiend'),
        (v_pack_id, 'Goyo Guardian'),
        (v_pack_id, 'Armory Arm'),
        (v_pack_id, 'Ancient Fairy Dragon'),
        (v_pack_id, 'Dark End Dragon'),
        (v_pack_id, 'Iron Chain Dragon'),
        (v_pack_id, 'Mist Wurm'),
        (v_pack_id, 'Brionac, Dragon of the Ice Barrier'),
        (v_pack_id, 'Giganticastle'),
        (v_pack_id, 'Mist Bird Clausolas'),
        (v_pack_id, 'Underworld Fighter Balmung'),
        (v_pack_id, 'Book of Moon'),
        (v_pack_id, 'Bottomless Trap Hole'),
        (v_pack_id, 'Compulsory Evacuation Device'),
        (v_pack_id, 'Dimensional Prison'),
        (v_pack_id, 'Fiendish Chain'),
        (v_pack_id, 'Mystical Space Typhoon'),
        (v_pack_id, 'Phoenix Wing Wind Blast'),
        (v_pack_id, 'Raigeki Break'),
        (v_pack_id, 'Sakuretsu Armor'),
        (v_pack_id, 'Smashing Ground'),
        (v_pack_id, 'Trap Hole'),
        (v_pack_id, 'Solemn Judgment'),
        (v_pack_id, 'Mirror Force'),
        (v_pack_id, 'Giant Trunade'),
        (v_pack_id, 'Dust Tornado'),
        (v_pack_id, 'Shrink'),
        (v_pack_id, 'Windstorm of Etaqua'),
        (v_pack_id, 'Gold Sarcophagus'),
        (v_pack_id, 'Torrential Tribute'),
        (v_pack_id, 'Call of the Haunted'),
        (v_pack_id, 'Brain Control'),
        (v_pack_id, 'Heavy Storm'),
        (v_pack_id, 'Ring of Destruction'),
        (v_pack_id, 'Starlight Road'),
        (v_pack_id, 'Lightning Vortex'),
        (v_pack_id, 'Nobleman of Crossout'),
        (v_pack_id, 'Nobleman of Extermination'),
        (v_pack_id, 'Shield Crush'),
        (v_pack_id, 'Tribute to the Doomed'),
        (v_pack_id, 'Back to Square One'),
        (v_pack_id, 'Black Horn of Heaven'),
        (v_pack_id, 'Horn of Heaven'),
        (v_pack_id, 'Ceasefire'),
        (v_pack_id, 'Creature Swap'),
        (v_pack_id, 'Malevolent Catastrophe'),
        (v_pack_id, 'Mage Power'),
        (v_pack_id, 'Megamorph'),
        (v_pack_id, 'Messenger of Peace'),
        (v_pack_id, 'Mirror Wall'),
        (v_pack_id, 'Needle Ceiling'),
        (v_pack_id, 'Premature Burial'),
        (v_pack_id, 'Snatch Steal'),
        (v_pack_id, 'Swords of Concealing Light'),
        (v_pack_id, 'Swords of Revealing Light'),
        (v_pack_id, 'Ultimate Offering'),
        (v_pack_id, 'United We Stand'),
        (v_pack_id, 'Wave-Motion Cannon');

END $$;
