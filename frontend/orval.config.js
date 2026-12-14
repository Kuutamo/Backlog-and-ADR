// Rajapintatyyppien generointi OpenAPI-kuvauksesta (T-02, ADR-008).
// Orval ei käytä TypeScriptin kääntäjärajapintaa, joten generointi ei sido TypeScript-versiota.
export default {
  api: {
    input: { target: "./openapi.json" },
    // Pelkät skeemat: asiakaskoodia ei generoida (`target` puuttuu).
    output: { schemas: "./src/api/model", client: "fetch", clean: true },
  },
};
