"""Explained planning prompts. Source-informed, not agronomist-validated advice."""
VERSION = 'planning-1'
CHECKED = '2026-12-14'
SOURCES = {
    'soil': dict(title='FAO: Soil and water', url='https://www.fao.org/4/r4082e/r4082e03.htm', scope='General soil-water principles; site measurements are still needed.'),
    'maize': dict(title='FAO: Water shortages and crop growth stages', url='https://www.fao.org/4/t7202e/t7202e05.htm', scope='General irrigation guidance; not a locally validated maize schedule.'),
    'rainwater': dict(title='CDC: Collecting rainwater and your health', url='https://www.cdc.gov/drinking-water/about/collecting-rainwater-and-your-health-an-overview.html', scope='General water-quality guidance from the US; check local requirements.'),
    'flood': dict(title='UNDRR: Words into Action — Multi-hazard early warning systems', url='https://www.undrr.org/words-into-action/guide-multi-hazard-early-warning', scope='General people-centred risk knowledge, warning communication and preparedness; local flood warnings and plans take precedence.'),
    'crop': dict(title='FAO: Agro-ecological zoning and land evaluation', url='https://www.fao.org/geospatial/our-focus/agro-ecological-zoning---land-evaluation/', scope='Explains matching crop requirements with climate, soil and site constraints; AdaptTrail does not run an FAO suitability model.'),
    'crop-water': dict(title='FAO: Crop water needs', url='https://www.fao.org/4/s2022e/s2022e07.htm', scope='Growing-period duration varies by crop, variety, climate and planting date; local data should take precedence.'),
    'water-conservation': dict(title='FAO: Improving water-use efficiency', url='https://www.fao.org/4/w3094e/w3094e04.htm', scope='General conservation principles; no site-specific irrigation method or schedule is prescribed.'),
    'resilient-farming': dict(title='FAO: Conservation Agriculture principles', url='https://www.fao.org/conservation-agriculture/overview/conservation-agriculture-principles/en', scope='General principles of soil cover, reduced disturbance and species diversification; practices require local adaptation.'),
    'ipm': dict(title='FAO: Integrated Pest Management', url='https://www.fao.org/agriculture/crops/thematic-sitemap/theme/spi/scpi-home/managing-ecosystems/integrated-pest-management/ipm-how/en/', scope='Integrated, crop- and location-specific pest management; no pesticide prescription is generated.'),
    'agroforestry': dict(title='FAO: Agroforestry', url='https://www.fao.org/sustainable-forest-management-toolbox/modules/agroforestry/2/en', scope='Site-specific integration of trees with crops or livestock; suitability and design require local assessment.'),
}


def add_guidance(approach, values, result):
    """Append actionable prompts once at save time, preserving old check indices."""
    cards = []
    gaps = []
    crop = ' '.join(values.get('crop', '').casefold().split())
    maize = crop in {'maize', 'corn', 'grain maize'} and approach == 'garden-mulch'

    def add(rule, title, action, why, factors, source=None, priority='Plan next'):
        # Explicit allowlisted factors; never infer conditions from free-text notes.
        basis = [{'name': key, 'value': values.get(key, 'unknown')} for key in factors]
        cards.append(dict(rule=rule, title=title, action=action, why=why, factors=basis,
                          priority=priority, source=(SOURCES[source] | {'checked': CHECKED}) if source else None,
                          basis_kind='Source-informed AdaptTrail suggestion' if source else 'AdaptTrail planning suggestion'))

    # Crop-selection prompts are shared across approaches, but never rank or approve a crop.
    if crop:
        add('crop-variety-local-check', 'Verify the crop and variety locally',
            'Ask a local extension adviser or trusted seed supplier whether this crop and variety are recommended for your area, including known pest and disease pressures.',
            'A crop name and broad region do not establish variety performance, seed quality or resistance to local pests and diseases.',
            ['crop', 'country', 'region'], 'crop')
    else:
        add('crop-identification-first', 'Identify the crop you are considering',
            'Record the intended crop and, if known, its variety before comparing local growing-season, soil and water requirements.',
            'Without a crop and variety, crop-specific requirements cannot be checked. This assessment does not suggest or rank crops.',
            ['country', 'region'])
    add('crop-season-fit', 'Compare crop duration with the local growing season',
        'Check the locally reported planting window and expected crop duration with an extension adviser; confirm the crop can mature within the available growing period.',
        'Growing duration varies with crop, variety, climate and planting date. A broad climate label or short weather forecast cannot confirm a suitable planting window.',
        ['crop', 'climate', 'country', 'region'], 'crop-water')
    add('crop-site-requirements', 'Compare crop needs with site conditions',
        'Ask a local adviser to compare the crop requirements with your soil, drainage, water reliability and any known flooding or erosion constraints before planting.',
        'Soil texture and self-reported water availability are incomplete site measurements. This platform does not assess soil depth, pH, nutrients, salinity, slope or flood level.',
        ['crop', 'soil', 'drainage', 'water'], 'crop', 'Check first')

    if approach == 'garden-mulch':
        if values.get('drainage') == 'poor':
            add('drainage-first', 'Check drainage first',
                'Record any standing water and ask a local agricultural adviser to assess poor drainage before changing soil cover or watering.',
                'Saturated soil leaves less air for roots. Low water availability elsewhere does not mean this soil needs more water.',
                ['drainage', 'water'], 'soil', 'Check first')
        if values.get('soil') == 'sandy':
            add('sandy-observation', 'Watch how moisture changes',
                'Record soil moisture observations before and after rain or watering; use these records when discussing a watering plan locally.',
                'Sandy soils generally hold less plant-available water than loam. Soil type alone does not determine a watering amount or interval.',
                ['soil'], 'soil')
        elif values.get('soil') == 'clay' and values.get('drainage') != 'poor':
            add('clay-observation', 'Observe water movement',
                'Check and record whether water remains on the surface after rain or watering before changing your soil-cover plan.',
                'Water usually enters clay more slowly than sand; actual structure and drainage also matter.',
                ['soil', 'drainage'], 'soil')
        if maize:
            stage = values.get('growth', 'unknown')
            if stage in {'flowering', 'grain filling'}:
                add('maize-sensitive-stage', 'Discuss the maize water plan',
                    'Review your maize water supply and current soil moisture with a local agricultural adviser during flowering or grain filling.',
                    'FAO identifies flowering and grain filling as maize stages sensitive to water shortages. This does not tell us whether your field is currently short of water.',
                    ['crop', 'growth', 'water'], 'maize', 'Check first')
            else:
                add('maize-stage-check', 'Identify the maize growth stage',
                    'Confirm whether your maize is at seedling, vegetative, flowering, grain filling or ripening stage before planning water use.',
                    'Maize sensitivity varies with growth stage. An established plant is not necessarily flowering; soil cover alone does not meet crop water needs.',
                    ['crop', 'growth'], 'maize')
                if stage in {'unknown', 'established', 'not applicable'}:
                    gaps.append('Specific maize growth stage')
        else:
            gaps.append('Crop-specific guidance is unavailable: only maize planning prompts are included in this release.')
        if values.get('materials') in {'no', 'unknown'}:
            add('materials-check', 'Check available materials',
                'List possible soil-cover materials and ask a local adviser to check their suitability and cost before obtaining them.',
                'Suitable material has not been confirmed. Free-text resource notes are saved but are not checked for contamination, pests or suitability.',
                ['materials', 'budget'])
        if values.get('water') == 'low':
            add('limited-water', 'Plan around the water available',
                'Record the water you can access and ask for a locally appropriate plan using your crop stage and actual soil moisture.',
                'You report limited water. This answer is not a measurement of soil dryness or a diagnosis of drought.',
                ['water', 'growth'])
    if approach == 'rainwater' and values.get('use') in {'drinking or cooking', 'food crops'}:
        add('rainwater-quality', 'Resolve water-quality questions first',
            'Ask local water-quality or health services about safe sources and testing before using collected rainwater for food crops, drinking or cooking.',
            'Collected rainwater can contain germs or chemicals even when it looks clean. A forecast and an available tank do not establish safety.',
            ['use', 'storage'], 'rainwater', 'Check first')
    if values.get('budget') == 'low':
        add('budget-plan', 'Check costs before spending',
            'List setup and upkeep costs and available support before committing money to this approach.',
            'A low budget changes what may be practical. No local prices or affordability calculation are available.', ['budget'])
    if values.get('maintenance') == 'unavailable':
        add('upkeep-plan', 'Arrange help with upkeep',
            'Identify someone who can maintain the approach, or review an alternative with lower upkeep needs before starting.',
            'You reported no maintenance capacity; having materials alone does not resolve that constraint.', ['maintenance'], priority='Check first')
    # Water-conservation prompts are practical checks, not calculated savings or prescriptions.
    add('water-use-baseline', 'Understand where water is used',
        'List the main water uses for this project and record a simple, repeatable estimate or observation before changing practices.',
        'A baseline helps compare records over time, but estimates are not meter readings and do not prove that a change saved water.',
        ['water', 'measurement'], 'water-conservation')
    add('water-loss-check', 'Check for avoidable water loss',
        'Look over accessible taps, hoses, connections, channels and storage for visible leaks or overflow; arrange safe repairs or local help where needed.',
        'Visible leaks can waste water, but this check does not measure losses or assess pipe, pump or electrical safety.',
        ['water', 'maintenance'], 'water-conservation')
    if approach == 'rainwater':
        add('water-storage-safety', 'Maintain rainwater storage safely',
            'Keep tanks covered and screened, check gutters and overflow paths, and prevent debris, animals and chemicals from contaminating stored water.',
            'Safe storage reduces some contamination and pest risks, but appearance alone cannot confirm water is safe to drink or use on food.',
            ['storage', 'use'], 'rainwater', 'Check first')
    if approach == 'garden-mulch':
        add('water-application-review', 'Review watering practices before using more water',
            'Observe soil moisture and plant condition, check for runoff, and ask a local adviser whether timing or delivery methods could reduce avoidable losses.',
            'The right practice depends on crop, growth stage, soil and local conditions. AdaptTrail does not set irrigation amounts or schedules.',
            ['crop', 'growth', 'soil', 'water'], 'water-conservation')
    if approach == 'water-log':
        add('water-record-consistency', 'Track water use consistently',
            'Record the same water-use measure, unit, source and time period each time; note estimates separately from meter readings.',
            'Consistent records make comparisons clearer, but they do not establish the cause of a change or calculate water saved.',
            ['measurement', 'water'])

    if approach == 'water-log':
        add('measurement-plan', 'Make your records comparable',
            'Choose a metric, unit, repeatable method and measurement period; record a baseline before making changes.',
            'Consistent records help describe differences. They do not establish that a particular action caused the change.', ['measurement'])

    if approach in {'garden-mulch', 'rainwater'}:
        add('flood-exposure-observation', 'Record local signs of flood exposure',
            'After heavy rain, from a safe place, record where water collects or flows and ask neighbours about past flooding. Do not enter floodwater to inspect a site.',
            'Local observations can help describe exposure, but they do not calculate flood probability, depth or a safe building or field level.',
            ['drainage', 'climate'], 'flood')
        add('flood-warning-action-plan', 'Agree what to do when a flood warning is issued',
            'Identify trusted official local warning sources, who will share alerts and the actions people should take. Agree a safe place and route with local authorities or community responders.',
            'Warnings only help when people receive and understand them and have agreed actions. AdaptTrail does not issue official flood alerts or verify evacuation routes.',
            ['climate', 'maintenance'], 'flood', 'Check first')
        add('flood-protect-assets', 'Protect farm and water-system assets',
            'Before a locally issued flood warning, move seeds, tools, records and stored inputs to a secure raised location; keep fuels and chemicals contained and away from runoff.',
            'Floodwater can damage supplies and spread hazardous materials. The safest storage location depends on the site and must not obstruct access or evacuation.',
            ['budget', 'maintenance'], 'flood')
        add('flood-drainage-neighbour-check', 'Review drainage without shifting risk',
            'Ask a local authority or drainage adviser how to keep existing drains and outlets functioning safely. Do not block channels or divert runoff onto neighbouring land.',
            'Poorly planned drainage changes can transfer water and risk to other people. This prompt is not an engineering design or drainage-capacity assessment.',
            ['drainage'], 'flood')

    if approach == 'garden-mulch':
        add('drought-water-inventory', 'Review water sources before dry periods',
            'List each water source, its reliability across the season, storage available and other users who depend on it. Recheck the list as conditions change.',
            'A source that is available now may become unreliable during a dry period. This inventory does not measure supply or predict when a source will run short.',
            ['water', 'climate', 'budget'])
        add('drought-stress-monitoring', 'Keep a simple crop-stress record',
            'At a consistent time, record visible changes such as leaf rolling, wilting or poor recovery, alongside recent rain and soil-moisture observations.',
            'Repeated observations can help you notice changes early. These signs alone do not confirm drought or identify its cause.',
            ['crop', 'growth', 'water'])
        add('drought-contingency-plan', 'Agree on a dry-period response plan',
            'Discuss with a local agricultural adviser which plots, crops and growth stages need attention first, and identify practical backup water options before a shortage occurs.',
            'Priorities depend on the crop, growth stage, available supply and local conditions. This prompt does not prescribe irrigation amounts or guarantee crop protection.',
            ['crop', 'growth', 'water', 'budget'])
        add('soil-condition-baseline', 'Record the soil condition before making changes',
            'Choose a small, repeatable observation area. Record visible soil cover, surface crusting, exposed roots, standing water and any visible erosion; repeat observations after rain and during the growing season.',
            'A baseline helps you notice changes over time. These visual observations do not measure nutrient levels, soil organic matter or soil structure.',
            ['soil', 'drainage'])
        add('soil-test-before-amendments', 'Check soil fertility before adding inputs',
            'If you are considering fertiliser, lime, manure or another soil amendment, ask a local extension service or soil laboratory whether a soil test is appropriate. Follow locally recommended rates only after interpreting the result.',
            'Soil type alone cannot reveal nutrient deficiencies or the correct amendment. Unnecessary or excessive inputs can waste money and harm soil and water.',
            ['soil', 'budget'], priority='Check first')
        add('erosion-observation', 'Look for signs of soil erosion',
            'After rainfall, inspect the plot for runoff paths, rills, exposed roots or soil collecting at the lower edge. Record where they occur and discuss suitable erosion-control options with a local agricultural adviser.',
            'Visible erosion can indicate soil loss, but this observation does not quantify the loss or identify its cause.',
            ['soil', 'drainage'])
        if values.get('soil') == 'unknown':
            gaps.append('Soil type is unknown; identify it locally before selecting soil amendments or changing management.')
        if values.get('drainage') == 'unknown':
            gaps.append('Drainage has not been assessed; observe the plot after rainfall before changing watering or soil-cover practices.')

    # Broader climate-resilient farming prompts. These are discussion starters,
    # not prescriptions or guarantees; they are limited to the soil-cover farm pathway.
    if approach == 'garden-mulch':
        add('crop-diversity-review', 'Review opportunities to diversify crops',
            'List the crops grown on each plot and discuss locally suitable ways to spread production across crops or seasons with an extension adviser.',
            'Diversification may spread some production risks, but extra crops can add labour, input costs and market risks. AdaptTrail does not rank crop combinations.',
            ['crop', 'budget'], 'resilient-farming')
        add('crop-rotation-record', 'Record recent crop sequences before planning rotation',
            'Write down which crops and crop families occupied each plot in recent seasons, then ask an adviser which locally suitable rotation could interrupt recurring pest or disease cycles.',
            'Rotation depends on crop families, local pests, soil, markets and season length. This prompt does not generate a rotation schedule or guarantee pest control.',
            ['crop', 'soil'], 'ipm')
        add('intercropping-local-check', 'Check intercropping compatibility locally',
            'Ask a local extension adviser whether the proposed crop combination is compatible in planting time, spacing, water needs, maturity and harvest access before trying it on a small area.',
            'Intercropping combinations are context-specific and can increase competition for light, water, nutrients or labour. No companion-crop pairing is recommended here.',
            ['crop', 'water', 'budget'], 'resilient-farming')
        add('agroforestry-site-review', 'Assess tree integration before planting',
            'Discuss suitable locally adapted tree species, spacing, mature canopy, root competition, land rights and maintenance with an agroforestry adviser; trial a small area first where appropriate.',
            'Trees can affect crops, water, light and land use over many years. AdaptTrail does not select tree species, design spacing or establish site suitability.',
            ['soil', 'water', 'budget', 'maintenance'], 'agroforestry')
        add('ipm-field-monitoring', 'Monitor pests, diseases and beneficial organisms',
            'Inspect crops regularly and record the affected plant, location, visible symptoms and changes over time; seek a local diagnosis before choosing a control measure.',
            'Similar symptoms can have different causes. This prompt does not identify pests or diseases, set action thresholds or prescribe pesticides.',
            ['crop', 'growth'], 'ipm')
        add('ipm-safe-response', 'Review pest responses using integrated management',
            'Discuss prevention, field hygiene, resistant locally recommended varieties, physical or biological options and any necessary approved treatment with a trained local adviser.',
            'Pesticide choice and use are crop-, pest- and jurisdiction-specific. Follow product labels and local law; use trained applicators and protect people, pollinators, water and other non-target areas.',
            ['crop', 'budget', 'maintenance'], 'ipm', 'Check first')
        add('climate-risk-season-review', 'Review seasonal climate risks and farm contingencies',
            'Keep a seasonal record of locally observed rainfall shifts, heat, dry spells, flooding and crop disruptions; agree practical response options with farmers and local advisers before the next season.',
            'Past observations support discussion but do not predict future conditions. AdaptTrail does not provide seasonal forecasts or quantify climate risk.',
            ['climate', 'crop', 'water'], 'resilient-farming')

    weather = result.get('weather')
    if weather:
        rain = any(day['precipitation'] > 0 for day in weather['days'][1:])
        if approach == 'rainwater':
            action = ('Check collection surfaces, storage capacity and overflow before the forecast rain; do not treat forecast rainfall as collected water volume.' if rain else
                      'Check current stored water and supply options; do not assume the collection system will refill during the three forecast days.')
        else:
            action = ('Check actual soil moisture before deciding to water, even when rain is forecast.' if rain else
                      'Check actual soil moisture and available water; three forecast days without rain do not establish drought.')
        add('weather-context', 'Use the forecast as context', action,
            'The saved town forecast may differ from your site and can change. It supplies no crop-specific watering threshold.', [])
        cards[-1]['weather_basis'] = dict(location=weather['location']['label'], retrieved_at=weather['retrieved_at'],
                                         dates=[day['date'] for day in weather['days'][1:]], rain_forecast=rain)
        cards[-1]['source'] = dict(title='Open-Meteo: saved weather data',url='https://open-meteo.com/',checked=CHECKED,
                                  scope='Forecast data only; the planning suggestion is written by AdaptTrail.')
    else:
        gaps.append('No weather snapshot: no weather-based suggestion was generated.')
    if approach == 'garden-mulch':
        gaps.append('Current soil moisture is not measured by this platform.')
    if approach in {'garden-mulch', 'rainwater'}:
        gaps.append('Flood exposure, site elevation and drainage capacity are not measured by this platform; seek local risk information.')
    cards.sort(key=lambda card: card['priority'] != 'Check first')
    for card in cards:
        card['check_index'] = len(result['checks'])
        result['checks'].append(card['action'])
    result['guidance'] = dict(version=VERSION, cards=cards, gaps=gaps, maize=maize,
        scope='Maize planning prompts plus selected soil, resource and weather checks.' if maize else 'General planning checks for the selected approach; no crop-specific recommendation.',
        limitation='Source-informed rules, not a locally validated agricultural recommendation. No irrigation amounts, yield forecasts, suitability scores or quantified water savings are calculated.')
    return result
