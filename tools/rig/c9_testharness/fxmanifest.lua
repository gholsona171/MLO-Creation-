fx_version 'cerulean'
game 'gta5'
lua54 'yes'
description 'LOCAL TEST ONLY: lets the test operator run commands, read state and take screenshots over 127.0.0.1. Never install on the VPS.'
shared_script '@ox_lib/init.lua'
server_scripts { '@oxmysql/lib/MySQL.lua', 'server.lua' }
client_script 'client.lua'
