import express from "express";
import { suggest } from "../controllers/recipesController.js";
import limiter from '../middlewares/rateLimitMiddleware.js'
import anonymousId from "../middlewares/anonymousIDMiddleware.js";
const router = express.Router();

// Rate-limited route
router.post("/suggest", limiter, anonymousId, suggest)

export default router;