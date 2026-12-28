-- Probe for garrison-test.py: every kind of garrison house on the map, taken from its nearest one.
local gameLoaded, gameTick = WorldLoaded, Tick
local me, enemy, spare
local running = 0

local function report(ok, what)
	print((ok and "ok   " or "FAIL ") .. what)
end

local function after(ticks, f)
	Trigger.AfterDelay(ticks, f)
end

-- Polls until test() holds, then f(true); f(false) when the time is up.
local function await(ticks, test, f)
	if test() then
		f(true)
	elseif ticks <= 0 then
		f(false)
	else
		after(5, function() await(ticks - 5, test, f) end)
	end
end

local open = { Clear = true, Road = true, Rough = true, Beach = true, Snow = true, Highland = true, Urban = true, Bridge = true }

local function free(house, nearest, wanted)
	local cells = {}
	for r = nearest, nearest + 6 do
		for x = -r, r do
			for y = -r, r do
				local cell = house.Location + CVec.New(x, y)
				if #cells < wanted and math.max(math.abs(x), math.abs(y)) == r and open[Map.TerrainType(cell)]
					and #Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.New(1100), function(a)
						return a.HasProperty("Health") or a.HasProperty("Owner") and a.Owner == house.Owner end) == 0 then
					cells[#cells + 1] = cell
				end
			end
		end
	end

	return cells
end

local function make(kind, owner, cell)
	return Actor.Create(kind, true, { Owner = owner, Location = cell })
end

local function at(cell, kind)
	for _, a in ipairs(Map.ActorsInCircle(Map.CenterOfCell(cell), WDist.FromCells(2))) do
		if a.Type == kind and a.Location == cell then return a end
	end
end

local function done()
	running = running - 1
	if running == 0 then print("PROBE DONE") end
end

local function garrison(house, kind, fight)
	local cell, neutral = house.Location, house.Owner
	local near = free(house, 3, 8)
	report(#near == 8, kind .. " has open ground around it at " .. tostring(cell))
	local eye = make("camera", me, cell)
	local engineer = make("e6", me, near[1])
	report(not house.HasPassengers and engineer.CanCapture(house), kind .. " neutral and empty, an Engineer may take it")
	-- Nobody can walk into a building that the camera has not uncovered yet.
	after(40, function() engineer.Capture(house) end)
	await(800, function() return house.Owner == me end, function(taken)
		report(taken, kind .. " captured by an Engineer")
		if not taken then return done() end
		local squad = {}
		for i, soldier in ipairs({ "e1", "e1", "e3", "e1", "e1", "e1" }) do
			squad[i] = make(soldier, me, near[i + 1])
			squad[i].Stance = "HoldFire"
		end
		for i = 1, 5 do squad[i].EnterTransport(house) end
		await(700, function() return house.PassengerCount == 5 end, function(full)
			report(full, kind .. " holds five soldiers: " .. house.PassengerCount)
			squad[6].EnterTransport(house)
			after(150, function()
				report(squad[6].IsInWorld and house.PassengerCount == 5, kind .. " has no room for a sixth")
				if squad[6].IsInWorld then squad[6].Destroy() end
				local thief = make("e6", enemy, near[8])
				report(not thief.CanCapture(house), kind .. " cannot be taken while soldiers are inside")
				thief.Destroy()
				local victim = make("harv", enemy, near[1])
				local health = victim.Health
				after(200, function()
					local left = victim.IsDead and 0 or victim.Health
					report(left < health, kind .. " shoots out: target " .. health .. " to " .. left)
					if not victim.IsDead then victim.Destroy() end
					local before = house.Health
					if fight then
						for _, c in ipairs(free(house, 3, 4)) do make("3tnk", enemy, c) end
						after(400, function()
							local now = house.IsDead and 0 or house.Health
							report(now < before, kind .. " is a target tanks choose themselves: " .. now)
							after(400, function()
								if not house.IsDead then house.Health = math.floor(house.MaxHealth * 0.49) end
							end)
						end)
					else
						house.Health = math.floor(house.MaxHealth * 0.49)
					end
					await(1500, function() return house.IsDead end, function(out)
						report(out, kind .. " dropped below half health" .. ", was at " .. before)
						for _, a in ipairs(enemy.GetActorsByType("3tnk")) do a.Destroy() end
						after(3, function()
							local alive = 0
							for i = 1, 5 do if not squad[i].IsDead and squad[i].IsInWorld then alive = alive + 1 end end
							local wreck = at(cell, kind .. ".wreck")
							report(alive == 5, kind .. " threw out " .. alive .. " living soldiers")
							report(wreck and wreck.Owner == neutral, kind .. " is a neutral wreck")
							after(60, function()
								for i = 1, 5 do
									if not squad[i].IsDead then
										squad[i].Move(near[i], 1)
									end
								end
							end)
							await(1700, function() return at(cell, kind) end, function(back)
								local again = at(cell, kind)
								report(back and again.Owner == neutral and again.Health == again.MaxHealth, kind .. " is whole and neutral again")
								local walked = 0
								for i = 1, 5 do
									if not squad[i].IsDead and squad[i].Location ~= cell then walked = walked + 1 end
								end
								report(walked == alive or fight, kind .. " let its soldiers walk away: " .. walked)
								if not back then return done() end
								local second = make("e6", me, near[2])
								second.Capture(again)
								await(800, function() return again.Owner == me end, function(retaken)
									report(retaken, kind .. " captured a second time")
									local guest = make("e1", me, near[3])
									guest.EnterTransport(again)
									await(500, function() return again.PassengerCount == 1 end, function(loaded)
										report(loaded, kind .. " takes a soldier again")
										after(900, function()
											report(not again.IsDead and again.Owner == me, kind .. " stays mine while a soldier is inside")
											if again.IsDead then return done() end
											again.UnloadPassengers()
											after(200, function()
												report(not guest.IsDead and guest.IsInWorld and again.PassengerCount == 0, kind .. " unloads on order")
												await(900, function() return again.IsDead end, function()
													after(3, function()
														local last = at(cell, kind)
														report(last and last.Owner == neutral, kind .. " left empty is neutral again")
														eye.Destroy()
														done()
													end)
												end)
											end)
										end)
									end)
								end)
							end)
						end)
					end)
				end)
			end)
		end)
	end)
end

WorldLoaded = function()
	if gameLoaded then gameLoaded() end
	me, enemy = Player.GetPlayer("Multi0"), Player.GetPlayer("Dummy")
	after(50, function()
		local fight = true
		for _, kind in ipairs({ "ezchurch", "ezhouse", "ezlighthouse" }) do
			for _, a in ipairs(Map.ActorsInWorld) do
				if a.Type == kind and #free(a, 3, 8) == 8 then
					running = running + 1
					garrison(a, kind, fight)
					fight = false
					break
				end
			end
		end
	end)
end

Tick = function()
	if gameTick then gameTick() end
end
