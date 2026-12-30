scoreboard players operation #x bc += #x bc
$scoreboard players add #x bc $(i)
execute store result score #j bc run random value 0..2
scoreboard players operation #x bc += #j bc
data modify storage boomcity:pop at set value {}
$data modify storage boomcity:pop at.i set value $(i)
execute store result storage boomcity:pop at.n int 1 run scoreboard players get #x bc
function boomcity:zz/pos2 with storage boomcity:pop at
