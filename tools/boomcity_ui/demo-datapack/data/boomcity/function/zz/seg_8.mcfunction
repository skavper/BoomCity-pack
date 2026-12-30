execute if score #t8 bc matches 26.. run return run function boomcity:zz/end {i:8}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p8.t int 1 run scoreboard players get #t8 bc
function boomcity:zz/text with storage boomcity:pop p8
scoreboard players add #t8 bc 1
