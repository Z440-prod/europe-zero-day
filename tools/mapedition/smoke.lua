-- Probe for smoke.py: country gating, national production, drone carriers, every unit renders, naval
-- combat, a computer player with every support power, and computer players building.
local countries = { "england", "france", "germany", "italy", "spain", "poland", "ukraine", "russia", "turkey", "sweden" }
local me, enemy

local function report(ok, what)
	print((ok and "ok   " or "FAIL ") .. what)
end

local function make(kind, owner, x, y)
	return Actor.Create(kind, true, { Owner = owner, Location = CPos.New(x, y) })
end

local function gating(i, hx, hy, done)
	if i > #countries then
		return done()
	end

	local country = countries[i]
	local hq = make("ezhq." .. country, me, hx, hy)
	Trigger.AfterDelay(5, function()
		local others = 0
		for _, c in ipairs(countries) do
			if c ~= country and me.HasPrerequisites({ "bonus." .. c }) then others = others + 1 end
		end

		report(me.HasPrerequisites({ "bonus." .. country }) and others == 0, "HQ grants only " .. country)
		hq.Destroy()
		Trigger.AfterDelay(5, function() gating(i + 1, hx, hy, done) end)
	end)
end

local function production(x, y)
	make("ezhq.germany", me, x + 9, y)
	Trigger.AfterDelay(10, function()
		-- The player wrapper only lists queues that were enabled when it was made.
		me = Player.GetPlayer("Multi0")
		me.Build({ "ezmbt" })
		report(not me.IsProducing("ezmbt"), "shared tank hidden with a German HQ")
		local accepted = me.Build({ "ezleopard" }, function() report(true, "Leopard produced") end)
		report(accepted and me.IsProducing("ezleopard"), "Leopard buildable with a German HQ")
	end)
end

local function carriers(x, y)
	for i, kind in ipairs({ "ezswarm", "ezfpvtruck", "ezlancet" }) do
		local target = make("fix", enemy, x + 6, y + i * 7)
		local shooter = make(kind, me, x, y + i * 7)
		local full = target.Health
		Trigger.AfterDelay(10, function() shooter.Attack(target, true, true) end)
		Trigger.AfterDelay(500, function()
			local left = target.IsDead and 0 or target.Health
			local state = shooter.IsDead and "dead" or (shooter.IsIdle and "idle" or "busy")
			report(left < full, kind .. " damages its target (" .. left .. "/" .. full .. ", shooter " .. state .. ")")
		end)
	end
end

local function duel(kind, x, y, done)
	local target = make("dd", enemy, x + 4, y)
	-- A destroyer that shoots back often sinks the sea drone first; this checks that the attack lands.
	target.Stance = "HoldFire"
	local shooter = make(kind, me, x, y)
	local full = target.Health
	Trigger.AfterDelay(10, function() shooter.Attack(target, true, true) end)
	Trigger.AfterDelay(400, function()
		local left = target.IsDead and 0 or target.Health
		report(left < full, kind .. " fights a destroyer (" .. left .. "/" .. full .. ")")
		if not target.IsDead then target.Destroy() end
		if not shooter.IsDead then shooter.Destroy() end
		done()
	end)
end

-- Something left to shoot at, well away from Bot1, and visible to it.
local function targets()
	local at = EnemyStarts[1]
	for i = 0, 3 do
		make("apwr", Player.GetPlayer("Bot2"), at[1] - 6 + i * 4, at[2] + 6)
	end

	make("camera", enemy, at[1], at[2] + 6)
end

-- Bot1 gets every headquarters and, in three steps, the buildings behind the commander and strategic powers.
local function arsenal()
	local x, y = BotX, BotY
	for i, country in ipairs(countries) do
		make("ezhq." .. country, enemy, x - 12 + (i - 1) % 5 * 3, y + 7 + math.floor((i - 1) / 5) * 3)
	end

	for i = 0, 11 do make("apwr", enemy, x - 14 + i % 6 * 4, y - 12 - math.floor(i / 6) * 4) end
	make("fact", enemy, x + 8, y - 6)
	make("weap", enemy, x + 8, y + 3)
	make("dome", enemy, x - 10, y - 3)
	make("syrd", enemy, WaterX + 1, WaterY + 4)
	-- The bot only targets what it can see.
	for _, at in ipairs(EnemyStarts) do make("camera", enemy, at[1], at[2]) end
	make("camera", enemy, StartX, StartY)
	targets()
	Trigger.AfterDelay(900, function()
		targets()
		print("tick " .. DateTime.GameTime .. ": Bot1 gets a tech centre")
		make("atek", enemy, x - 10, y + 2)
	end)
	Trigger.AfterDelay(1800, function()
		targets()
		print("tick " .. DateTime.GameTime .. ": Bot1 gets Strategic Command")
		make("ezhvcms", enemy, x - 6, y - 3)
	end)
end

local function parade(x, y)
	local placed, skipped = 0, {}
	-- Power-strike aircraft crash without the target their support power gives them.
	local strikes = { ezhvbomber = true, ezhvcruise = true, ezflyby = true, ezprecisionmissile = true, ezraid = true }
	for i, kind in ipairs(Units) do
		local ok = not strikes[kind] and pcall(make, kind, me, x + (i - 1) % 12 * 2, y + math.floor((i - 1) / 12) * 2)
		if ok then placed = placed + 1 else table.insert(skipped, kind) end
	end

	print("parade: " .. placed .. " placed, not placeable: " .. table.concat(skipped, " "))
end

WorldLoaded = function()
	me = Player.GetPlayer("Multi0")
	enemy = Player.GetPlayer("Bot1")
	local start = CPos.New(StartX, StartY)
	local x, y = start.X, start.Y
	Camera.Position = Map.CenterOfCell(start)
	Trigger.AfterDelay(25, function()
		me.Cash = 200000
		make("fact", me, x - 8, y - 6)
		for i = 0, 3 do make("apwr", me, x - 10 + i * 4, y + 6) end
		make("dome", me, x + 3, y - 7)
		make("atek", me, x + 7, y - 7)
		make("fix", me, x + 11, y - 7)
		make("tent", me, x - 12, y - 1)
		make("ezhub", me, x - 12, y + 2)
		gating(1, x + 9, y, function()
			duel("dd", WaterX, WaterY + 1, function()
				-- Destroyed ships leave their cells a few ticks later, and the bot may have moved them: use another lane.
				Trigger.AfterDelay(20, function() duel("ezsea", WaterX, WaterY + 6, function() end) end)
			end)

			production(x, y)
			parade(x - 10, y + 11)
			carriers(x + 22, y - 14)
		end)
	end)

	-- Computer players are judged before Bot1's strikes start on them.
	Trigger.AfterDelay(2500, function()
		-- Bot1 is about to be handed every headquarters, so only the other two show what computers build.
		for _, name in ipairs({ "Bot2", "Bot3" }) do
			local bot = Player.GetPlayer(name)
			local hqs = 0
			for _, c in ipairs(countries) do hqs = hqs + #bot.GetActorsByType("ezhq." .. c) end
			local all, ez = bot.GetActors(), 0
			for _, a in ipairs(all) do
				if string.sub(a.Type, 1, 2) == "ez" then ez = ez + 1 end
			end

			report(hqs <= 1, name .. " built " .. hqs .. " HQ, " .. ez .. " mod actors of " .. #all)
		end

		local built = 0
		for _, name in ipairs({ "Bot2", "Bot3" }) do
			for _, c in ipairs(countries) do built = built + #Player.GetPlayer(name).GetActorsByType("ezhq." .. c) end
		end

		report(built > 0, "computer players build headquarters")
		arsenal()
	end)

	Trigger.AfterDelay(5200, function() print("PROBE DONE") end)
end
