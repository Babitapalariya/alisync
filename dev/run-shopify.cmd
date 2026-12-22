@echo off
setlocal
cd /d "%~dp0.."
call shopify.cmd app dev --config local --store alisync-testing.myshopify.com
