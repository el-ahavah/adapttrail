# Explained planning guidance: first release

Stage 3 adds deterministic planning prompts in `guidance.py` (`planning-1`), saved under assessment version `preliminary-3-explained`. It uses no AI service and makes no suitability score, irrigation-amount calculation, crop-yield forecast or drought prediction.

## Supported scope

The existing three approaches remain: soil cover, rainwater collection and water monitoring. Only soil-cover assessments recognize exact crop names `maize`, `corn` and `grain maize`, after case and whitespace normalization. Mixed crops, other spellings and all other crops receive an explicit unsupported-crop message. Country and region do not classify crops, soil or suitability. Resource text is context only; structured material availability, budget and upkeep answers drive planning prompts.

Growth choices now include vegetative, flowering, grain filling and ripening, alongside the older unknown, seedling, established and not-applicable choices. An established plant is never inferred to be flowering. Unknown and ambiguous stages produce a request to identify the stage, not a watering prescription.

## Rule map

| Rule | Trigger | Purpose | Basis |
| --- | --- | --- | --- |
| drainage-first | Soil cover + poor drainage | Observe and request drainage assessment before changing cover or watering | FAO soil-water principles |
| sandy-observation | Soil cover + sandy soil | Record moisture changes for local planning | FAO soil-water principles |
| clay-observation | Soil cover + clay, without reported poor drainage | Observe surface water | FAO soil-water principles |
| maize-sensitive-stage | Supported crop + flowering or grain filling, for soil cover | Review supply and soil moisture with local advice | FAO crop-growth guidance |
| maize-stage-check | Supported crop + any other stage, for soil cover | Confirm stage without assuming maturity | FAO crop-growth guidance |
| materials-check | Soil cover + materials absent/unknown | Check material suitability and cost | AdaptTrail planning logic |
| limited-water | Soil cover + low water | Document supply without inferring soil dryness | AdaptTrail planning logic |
| rainwater-quality | Rainwater for food crops or drinking/cooking | Seek water-quality advice before use | CDC guidance |
| budget-plan | Low budget | Identify setup and upkeep costs | AdaptTrail planning logic |
| upkeep-plan | Maintenance unavailable | Arrange support before starting | AdaptTrail planning logic |
| measurement-plan | Water monitoring | Plan comparable baseline records | AdaptTrail recordkeeping logic |
| soil-condition-baseline | Soil cover | Record visible soil-cover, crusting, runoff and erosion observations over time | AdaptTrail observation prompt; not a soil test |
| drought-water-inventory | Soil cover | List water sources, seasonal reliability, storage and competing users | AdaptTrail preparedness prompt; no supply measurement |
| drought-stress-monitoring | Soil cover | Record repeated visible crop changes alongside rain and soil-moisture observations | AdaptTrail observation prompt; not a drought diagnosis |
| drought-contingency-plan | Soil cover | Discuss crop/stage priorities and backup sources with a local adviser before shortages | AdaptTrail planning prompt; no irrigation prescription |
| flood-exposure-observation | Soil cover or rainwater | Record safe observations of water accumulation/flow and local flood history | UNDRR risk-awareness principles; not a flood-risk calculation |
| flood-warning-action-plan | Soil cover or rainwater | Identify official warning sources, alert-sharing roles and locally agreed safe actions | UNDRR people-centred warning/preparedness principles; not an official alert |
| flood-protect-assets | Soil cover or rainwater | Move vulnerable supplies and records to a secure location before a warning; contain hazardous materials | AdaptTrail preparedness prompt |
| flood-drainage-neighbour-check | Soil cover or rainwater | Seek local advice on maintaining drainage without shifting runoff risk | AdaptTrail precaution; not an engineering design |
| crop-identification-first | Any supported approach when crop is blank | Identify crop and variety before checking crop requirements | AdaptTrail planning prompt; no crop recommendation |
| crop-variety-local-check | Any supported approach when crop is supplied | Verify locally recommended crop/variety, seed quality and pest/disease pressures | FAO land-evaluation context; local validation required |
| crop-season-fit | Any supported approach | Compare local planting window and crop duration with advice from extension services | FAO crop-water/growing-period context; no planting calendar generated |
| crop-site-requirements | Any supported approach | Ask an adviser to compare crop needs with soil, drainage, water and known site constraints | FAO land-evaluation context; no suitability score or site measurements |
| soil-test-before-amendments | Soil cover | Seek soil-laboratory or extension advice before applying fertiliser, lime, manure or other amendments | AdaptTrail precaution; no nutrient diagnosis or application rate |
| erosion-observation | Soil cover | Observe runoff paths, rills, exposed roots and deposited soil after rain | AdaptTrail observation prompt; local assessment required |
| weather-context | Successfully saved weather snapshot | Check site conditions using forecast context | Saved Open-Meteo data + AdaptTrail planning logic |
| water-use-baseline | All supported approaches | Record main water uses and a repeatable baseline | FAO water-conservation principles + AdaptTrail recordkeeping |
| water-loss-check | All supported approaches | Check accessible fittings, channels and storage for visible leaks or overflow | FAO water-conservation principles; no technical safety inspection |
| water-storage-safety | Rainwater collection | Keep storage covered and screened, maintain gutters/overflow and reduce contamination risks | CDC rainwater health guidance; visual checks do not establish potability |
| water-application-review | Soil cover | Observe soil and plant conditions, check runoff and seek local advice on efficient delivery | FAO water-conservation principles; no irrigation schedule or amount |
| water-record-consistency | Water monitoring | Keep units, methods, sources and periods consistent; distinguish estimates from meter readings | FAO water-conservation principles + AdaptTrail recordkeeping |

Check-first constraints appear before general planning steps. Low water availability does not override reported poor drainage. Unknown values never become favourable conditions. Forecast rain does not cancel soil checks; three dry forecast days do not diagnose drought. Missing weather generates an explicit limitation while preserving other suggestions.

## Crop selection and suitability boundaries

Crop-selection prompts now apply across all three supported assessment approaches. If a crop is named, the user is asked to verify the crop and variety with local extension services or a trusted seed supplier, compare the local planting window with expected crop duration, and review soil, drainage, water reliability and known site constraints with an adviser. If no crop is named, the user is asked to identify the intended crop before attempting those checks.

These prompts do not recommend or rank crops, generate a suitability score, confirm a variety's performance, produce a planting calendar or guarantee maturity. The current form does not collect verified soil depth, pH, nutrient status, salinity, slope, elevation, flood level, pest pressure, seed quality or locally validated crop thresholds. Country and region are context only and are not used to infer crop suitability. Local extension advice, seed certification and site-specific measurements remain necessary.

## Flood-risk and flood-management boundaries

The soil-cover and rainwater pathways now add four preparedness prompts: observe local water accumulation and past flood experience from a safe place; identify official local warning sources and agree how alerts will be shared; protect vulnerable farm supplies and records before a warning; and seek local drainage advice without diverting runoff onto neighbouring land.

AdaptTrail does not calculate flood probability, flood depth, site elevation, drainage capacity or safe evacuation routes. It does not issue or verify official warnings. Never enter floodwater to inspect a site, and follow local emergency services and authorities for warnings, evacuation and return decisions. Asset-protection steps must never delay evacuation or put people at risk. Floodwater may contaminate water sources and supplies; any water-quality or crop-safety decisions require appropriate local public-health and agricultural guidance.

## Drought preparedness boundaries

The soil-cover pathway now adds three preparedness prompts: inventory water sources and their seasonal reliability; keep repeatable observations of visible crop stress alongside rainfall and soil-moisture notes; and discuss crop and growth-stage priorities plus backup sources with a local agricultural adviser before a shortage occurs.

These prompts do not measure water supply, forecast drought, diagnose crop stress, determine crop-specific water requirements or prescribe irrigation quantities. Wilting and leaf rolling can have causes other than drought. A saved short-range weather forecast is context only and must not be treated as a seasonal drought outlook. Local water access, competing uses, crop needs and regional advice remain essential.

## Broader climate-resilient farming boundaries

The soil-cover pathway now includes seven planning prompts: review crop diversification opportunities; record recent crop sequences before discussing rotation; check intercropping compatibility with local advice; assess tree integration with an agroforestry adviser; monitor and record pest or disease symptoms; review integrated pest-management responses; and keep a seasonal record of locally observed climate risks and contingencies.

These are planning prompts, not prescriptions. AdaptTrail does not select crop combinations, generate crop-rotation schedules, determine intercropping compatibility, select tree species or spacing, diagnose pests or diseases, calculate treatment thresholds, recommend pesticide products or doses, predict seasonal climate conditions, or quantify climate risk. Local extension and agroforestry advice remains necessary. Any pesticide use must comply with local law and product labels and protect people, pollinators, water and other non-target areas. Use trained applicators where required.

The prompts are limited to the existing soil-cover farming pathway. They do not automatically appear in the rainwater-collection or water-monitoring pathways, and they do not add new structured crop or farm-history fields. User-entered crop, soil, water and climate answers remain context only; the rules do not infer suitability from a country or region.

## Water conservation boundaries

The three supported assessment approaches now include a basic water-use baseline and a visible-loss check. Soil-cover assessments also prompt users to observe soil moisture, plant condition and runoff before discussing watering timing or delivery methods with a local adviser. Rainwater assessments prompt covered and screened storage, clean collection surfaces and safe overflow management. Water-monitoring assessments prompt consistent records, units, sources and time periods, with estimates distinguished from meter readings.

These prompts do not measure total water use, quantify leakage, calculate savings, prescribe irrigation amounts or schedules, or certify storage water as safe. Do not climb onto roofs or handle electrical pumps or unsafe equipment to perform checks; use qualified local help where needed. Rainwater intended for drinking or cooking still requires locally appropriate water-quality advice and treatment. Reuse of greywater or other wastewater is not recommended by these prompts; check local public-health and agricultural requirements before any reuse.

## Soil health and fertility boundaries

The soil-cover pathway now adds three general planning prompts: a repeatable visual baseline, observation for possible erosion after rainfall, and a soil-test/extension-service check before applying fertiliser, lime, manure or other amendments. These prompts do not diagnose nutrient deficiencies, organic-matter levels, soil structure or erosion severity. Soil texture and visual appearance are not substitutes for a laboratory result. AdaptTrail does not calculate amendment types, application rates or treatment schedules. Local extension guidance and site-specific assessment remain necessary.

These additions use only the existing structured soil and drainage answers as context. They do not infer pH, nutrient status, salinity, compaction or organic matter, because the current assessment does not collect verified measurements for those properties.

## Sources and review status

Sources checked on 19 October 2026:

- [FAO: Soil and water](https://www.fao.org/4/r4082e/r4082e03.htm), sections 2.2–2.4. Used for general principles only, not numerical application schedules.
- [FAO: Influence of water shortages on yields](https://www.fao.org/4/t7202e/t7202e05.htm), section 2.2 and Table 2. Used for maize stage awareness, not yield estimates or a site-specific water allocation.
- [CDC: Collecting rainwater and your health](https://www.cdc.gov/drinking-water/about/collecting-rainwater-and-your-health-an-overview.html), dated 23 July 2024. General water-quality guidance from the US; local requirements must still be checked.
- [FAO: Improving water-use efficiency](https://www.fao.org/4/w3094e/w3094e04.htm). Used for general water-conservation context only; no local irrigation prescription is derived.
- [Open-Meteo](https://open-meteo.com/) supplies optional forecast data. Weather-provider attribution and license remain in the weather section. The provider does not author AdaptTrail's suggestions.

Sources inform the explanations; they do not endorse this engine. All suggested actions are AdaptTrail interpretations, not quotations. The displayed reference-check date is not an agronomist approval date. **Local agricultural review and farmer validation remain outstanding.** No named reviewer, independent verification or measured impact is claimed.

Before a real-world pilot of advice, have a local agricultural adviser review crop names, stages, regional applicability and constraint handling. Record the review scope and changes, then run the relevant regression cases. Until then, present this as preliminary planning support.

## Persistence and checklist behavior

Generation runs once when saving a new assessment, after the optional weather request. Each card stores its explanation, triggering answers, source metadata and the corresponding position in the saved check list. Source changes or later project-context edits do not recalculate old results.

New actions append to the check list, retaining the positions of existing basic checks. They use the existing preview, editable title, owner checks and duplicate-import constraint. Completed tasks can use the existing observation flow. Standalone assessments display prompts but do not import them into an arbitrary project. Older assessments without `guidance` still render normally.

No schema migration or new dependency is required. `tests/test_guidance.py` covers recognized/unsupported crops, explicit stages, conflicting constraints, weather presence/absence, action indices and lengths, saved source metadata, legacy results and assessment → task → observation. Hosted verification checks saved maize guidance, attribution, imports and ownership against PostgreSQL.

Stage 4 alerts, background monitoring and external messaging are not included.
