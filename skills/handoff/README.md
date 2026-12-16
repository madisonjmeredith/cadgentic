# handoff

`handoff` drafts a Jira comment in the house style. A handoff gives a ticket's finished work back to the reporter for review. A reply answers a ticket that asks a question. [resolve](../resolve/README.md) runs it unless you set a handoff skill of your own.

```text
/cadgentic:handoff ABC-123 handoff
/cadgentic:handoff ABC-123 reply
```

## Handoffs

A handoff tags the reporter, says where the work is ready for review and what changed, and links the page [qa](../qa/README.md) checked. Screenshots qa saved go in the comment as images. Steps going live still needs go under a bold `Deployment notes:` label, which is where [go-live](../go-live/README.md) looks for them.

It waits for your go-ahead. Then it posts the comment, assigns the ticket to the reporter, and moves it to the testing status if it isn't there yet.

## Replies

A reply answers the ticket's question. When the ticket asks for hours, a Sonnet agent reads the code and sizes each part the client can choose between in Claude hours (the time you'd log with Claude Code doing the build). A Shopify part over 4 hours says what takes the time. A reply posts only once you say so.

## Settings

- Testing status (`jira_testing_status`), `Testing` by default: where a ticket moves once the handoff posts.
