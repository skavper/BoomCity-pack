execute if score #t3 bc matches 22.. run return run function boomcity:zz/end {i:3}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p3.t int 1 run scoreboard players get #t3 bc
function boomcity:zz/text with storage boomcity:pop p3
scoreboard players add #t3 bc 1
