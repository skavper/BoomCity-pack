execute if score #t2 bc matches 22.. run return run function boomcity:zz/end {i:2}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p2.t int 1 run scoreboard players get #t2 bc
function boomcity:zz/text with storage boomcity:pop p2
scoreboard players add #t2 bc 1
