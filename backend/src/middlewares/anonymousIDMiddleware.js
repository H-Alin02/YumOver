import { z } from "zod";

const anonymousIdSchema = z.uuidv4();


const anonymousId = (req, res, next) => {
    const id = req.get("X-Anonymous-Id");
    const result = anonymousIdSchema.safeParse(id);
    if (!result.success) {
        req.anonymousId = null;
    } else req.anonymousId = id;
    next();
};

export default anonymousId;