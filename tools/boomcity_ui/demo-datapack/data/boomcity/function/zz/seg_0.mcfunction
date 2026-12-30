execute if score #t0 bc matches 22.. run return run function boomcity:zz/end {i:0}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p0.t int 1 run scoreboard players get #t0 bc
function boomcity:zz/text with storage boomcity:pop p0
scoreboard players add #t0 bc 1
