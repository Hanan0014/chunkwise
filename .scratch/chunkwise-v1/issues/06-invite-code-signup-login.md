# 06 · Invite-code signup and login

Status: ready-for-agent
Owner: Agent
Estimate: about 5 hours

## What to build
A student signs up with an invite code, logs in and stays logged in, and every non-public endpoint rejects anonymous calls. Built as the accounts module from ARCHITECTURE.md: a small interface (sign up, log in, identify the caller) with hashing and tokens hidden inside.

## Steps
1. Agent states assumptions and a step -> verify plan -> verify: you approve or adjust it
2. Write tests through the accounts interface first: bad code, used-up code, duplicate email, wrong password, expired token -> verify: the tests fail for the right reasons
3. Implement until the tests pass -> verify: all green
4. Add sign-up, login and logout screens and protect the API routes -> verify: manual run: a valid code signs up, an invalid code shows a clear message, an anonymous call is rejected
5. Give the owner a simple way to create invite codes with a use limit -> verify: create a code, use it, exhaust it

## Acceptance criteria
- [ ] Passwords are stored hashed
- [ ] Tokens expire
- [ ] Invite codes have use limits
- [ ] No password or token appears in logs
- [ ] Tests cover the five cases above

## Blocked by
- 03 · Walking skeleton
