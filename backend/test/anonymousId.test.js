import { test } from "node:test";
import assert from "node:assert/strict";
import anonymousId from "../src/middlewares/anonymousIDMiddleware.js";

test("An id that is not a UUID becomes null and the request goes on", () => {
    // Fake request
    const req = { get: () => "not a UUID" };

    // Fake next
    let nextCalled = false;
    const next = () => { nextCalled = true; };

    anonymousId(req, {}, next);

    assert.equal(req.anonymousId, null);
    assert.equal(nextCalled, true);
});