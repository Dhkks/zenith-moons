--!strict
-- A combo from combos.py into a KeyframeSequence, for any R15 or R6 rig (a character's, Roblox's block rig, a bot).
--
-- Use: push this file's text through the Studio MCP's execute_luau with two lines put in front of it:
--     local DATA = [==[ <the combo's .json> ]==]
--     local RIG = workspace.SomeRig   -- a Model with a HumanoidRootPart and its Motor6Ds
--     local IN_PLACE = false          -- true: leave the combo's movement out (a game script moves the body by "travel")
-- With the movement in (the default), the body travels away from HumanoidRootPart and snaps back when the
-- animation ends, as any root motion does on Roblox; a game moves HumanoidRootPart along "travel" to keep it.
-- It builds the sequence for that rig's kind (Humanoid.RigType: r15 or r6 half of the json) and puts it in
-- ServerStorage.PRCombos_DELETE (remove the folder before the place is saved for good). Register it with
-- KeyframeSequenceProvider:RegisterKeyframeSequence to play it in a Play without publishing.
--
-- The json gives each part's rotation against HumanoidRootPart (rest = all parts lined up, as on Roblox's
-- own rigs) and the root's move in body heights. Each joint's pose comes from the rig's own C0 and C1:
-- T = C0^-1 * P^-1 * C * C1, so a rig with other proportions or joint frames still gets the same motion.

local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")

local data = HttpService:JSONDecode(DATA)
local rig: Model = RIG
local humanoid = rig:FindFirstChildOfClass("Humanoid")
local kind = if humanoid and humanoid.RigType == Enum.HumanoidRigType.R6 then "r6" else "r15"
local half = data[kind]

-- joints by the part they move: a Motor6D (C0, C1) or, on the R15 bodies Roblox builds now, an AnimationConstraint,
-- whose two attachments' CFrames play C0 and C1 (a Pose drives either as its Transform). With Motor6Ds alone, a
-- Players:CreateHumanoidModelFromDescription R15 got sequences of the root only and never moved (Dec 1).
type Joint = { Part0: BasePart, Part1: BasePart, C0: CFrame, C1: CFrame }
local motors: { [string]: Joint } = {}
for _, d in rig:GetDescendants() do
	if d:IsA("Motor6D") and d.Part0 and d.Part1 then
		motors[d.Part1.Name] = { Part0 = d.Part0, Part1 = d.Part1, C0 = d.C0, C1 = d.C1 }
	elseif d:IsA("AnimationConstraint") and d.Attachment0 and d.Attachment1 then
		local a0, a1 = d.Attachment0, d.Attachment1
		motors[(a1.Parent :: BasePart).Name] =
			{ Part0 = a0.Parent :: BasePart, Part1 = a1.Parent :: BasePart, C0 = a0.CFrame, C1 = a1.CFrame }
	end
end

-- body height in studs at rest, for the root's move
local low, high = math.huge, -math.huge
for _, d in rig:GetDescendants() do
	if d:IsA("BasePart") and d.Name ~= "HumanoidRootPart" then
		low = math.min(low, d.Position.Y - d.Size.Y / 2)
		high = math.max(high, d.Position.Y + d.Size.Y / 2)
	end
end
local height = high - low

local index: { [string]: number } = {}
for i, name in half.parts do
	index[name] = i
end
-- rubber stretches: a part flown out along the segment above its joint (R15) or along itself (R6)
local sIndex: { [string]: number } = {}
for i, name in half.stretch_parts or {} do
	sIndex[name] = i
end

local seq = Instance.new("KeyframeSequence")
seq.Name = `{data.name}_{kind}`
seq.Loop = false
seq.Priority = Enum.AnimationPriority.Action

local missing = {}
for f = 1, #half.rot do
	local kf = Instance.new("Keyframe")
	kf.Time = (f - 1) / data.fps
	local root = Instance.new("Pose")
	root.Name = "HumanoidRootPart"
	root.Parent = kf
	local poses: { [string]: Pose } = { HumanoidRootPart = root }
	local function rot(name: string): CFrame
		if name == "HumanoidRootPart" then
			return CFrame.identity
		end
		local q = half.rot[f][index[name]]
		return CFrame.new(0, 0, 0, q[1], q[2], q[3], q[4])
	end
	for _, name in half.parts do -- parents come first in the json
		local m = motors[name]
		if not m or not m.Part0 then
			missing[name] = true
			continue
		end
		local parent = m.Part0.Name
		local t: CFrame
		if parent == "HumanoidRootPart" then
			local o = half.root[f]
			local move = Vector3.new(o[1], o[2], o[3])
			if IN_PLACE and half.travel then -- the game moves HumanoidRootPart by half.travel instead
				local tr = half.travel[f]
				move -= Vector3.new(tr[1], tr[2], tr[3])
			end
			local restC = m.C0 * m.C1:Inverse()
			local want = CFrame.new(restC.Position + move * height) * rot(name)
			t = m.C0:Inverse() * want * m.C1
		else
			t = m.C0.Rotation:Inverse() * rot(parent):Inverse() * rot(name) * m.C1.Rotation
		end
		local si = sIndex[name]
		local d = if si and half.stretch then half.stretch[f][si] * height else 0
		if d > 1e-4 then
			if half.stretch_along == "parent" then
				local above = motors[parent] -- the joint at the top of the segment above (elbow for a hand, hip for a shin)
				local dir = if above then (m.C0.Position - above.C1.Position).Unit else Vector3.new(0, -1, 0)
				t = m.C0:Inverse() * CFrame.new(dir * d) * m.C0 * t
			else
				t = t * m.C1:Inverse() * CFrame.new(0, -d, 0) * m.C1
			end
		end
		local pose = Instance.new("Pose")
		pose.Name = name
		pose.CFrame = t
		pose.EasingStyle = Enum.PoseEasingStyle.Linear
		pose.Parent = poses[parent] or root
		poses[name] = pose
	end
	kf.Parent = seq
end

local folder = ServerStorage:FindFirstChild("PRCombos_DELETE") or Instance.new("Folder")
folder.Name = "PRCombos_DELETE"
folder.Parent = ServerStorage
local old = folder:FindFirstChild(seq.Name)
if old then
	old:Destroy()
end
seq.Parent = folder
print(`[combos] {seq.Name}: {#half.rot} keyframes, {math.round(height * 100) / 100} studs tall`, next(missing) and missing or "")
