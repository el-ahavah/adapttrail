import json
import unittest
from unittest.mock import patch
from assessment import FIELDS, assess
from guidance import add_guidance
from app import app, database
from test_drafts import DraftTests


def answers(**changes):
    return {key: 'unknown' for key in FIELDS} | dict(crop='', resources='') | changes


def generate(approach='garden-mulch', weather=None, **changes):
    values = answers(**changes)
    result = assess(approach, values)
    if weather:
        result['weather'] = weather
    return add_guidance(approach, values, result)


class GuidanceRulesTests(unittest.TestCase):
    def test_maize_stage_is_explicit_not_inferred(self):
        for crop in ['maize', ' CORN ', 'Grain   Maize']:
            result = generate(crop=crop, growth='flowering', water='low')
            cards = result['guidance']['cards']
            self.assertTrue(result['guidance']['maize'])
            self.assertIn('maize-sensitive-stage', [c['rule'] for c in cards])
            self.assertTrue(next(c for c in cards if c['rule']=='maize-sensitive-stage')['source']['url'].startswith('https://www.fao.org/'))
        for stage in ['established', 'unknown', 'seedling', 'vegetative', 'ripening', 'not applicable']:
            ids = [c['rule'] for c in generate(crop='maize', growth=stage)['guidance']['cards']]
            self.assertNotIn('maize-sensitive-stage', ids)
            self.assertIn('maize-stage-check', ids)

    def test_unsupported_crops_and_approaches_are_not_classified(self):
        for crop in ['', 'tomato', 'maize and beans', 'cornflower', '<script>maize</script>']:
            guidance = generate(crop=crop)['guidance']
            self.assertFalse(guidance['maize'])
            self.assertTrue(any('Crop-specific guidance is unavailable' in gap for gap in guidance['gaps']))
        for approach in ['rainwater', 'water-log']:
            self.assertFalse(generate(approach, crop='maize', growth='flowering')['guidance']['maize'])

    def test_constraints_precede_general_steps_without_water_prescription(self):
        cards = generate(soil='sandy', drainage='poor', water='low', budget='low', maintenance='unavailable')['guidance']['cards']
        self.assertEqual(cards[0]['rule'], 'drainage-first')
        self.assertEqual(cards[1]['rule'], 'upkeep-plan')
        self.assertIn('does not mean this soil needs more water', cards[0]['why'])
        self.assertIn('limited-water', [c['rule'] for c in cards])
        self.assertIn('budget-plan', [c['rule'] for c in cards])
        self.assertNotIn('sandy-observation', [c['rule'] for c in generate()['guidance']['cards']])

    def test_soil_health_prompts_are_general_and_do_not_diagnose_fertility(self):
        result = generate(soil='sandy', drainage='unknown', crop='tomato')
        cards = result['guidance']['cards']
        rules = [card['rule'] for card in cards]
        self.assertIn('soil-condition-baseline', rules)
        self.assertIn('soil-test-before-amendments', rules)
        self.assertIn('erosion-observation', rules)
        fertility = next(card for card in cards if card['rule'] == 'soil-test-before-amendments')
        self.assertIn('soil laboratory', fertility['action'])
        self.assertIn('cannot reveal nutrient deficiencies', fertility['why'])
        self.assertNotIn('fertiliser rate', fertility['action'].lower())
        self.assertTrue(any('Drainage has not been assessed' in gap for gap in result['guidance']['gaps']))
        for card in cards:
            self.assertLessEqual(len(card['action']), 240)
            self.assertEqual(result['checks'][card['check_index']], card['action'])

    def test_soil_health_prompts_only_appear_for_soil_cover(self):
        for approach in ['rainwater', 'water-log']:
            rules = [card['rule'] for card in generate(approach)['guidance']['cards']]
            self.assertNotIn('soil-condition-baseline', rules)
            self.assertNotIn('soil-test-before-amendments', rules)
            self.assertNotIn('erosion-observation', rules)

    def test_drought_preparedness_prompts_are_practical_and_non_predictive(self):
        result = generate(climate='dry', crop='maize', growth='flowering', water='low')
        cards = result['guidance']['cards']
        rules = [card['rule'] for card in cards]
        self.assertIn('drought-water-inventory', rules)
        self.assertIn('drought-stress-monitoring', rules)
        self.assertIn('drought-contingency-plan', rules)
        for card in cards:
            self.assertLessEqual(len(card['action']), 240)
            self.assertEqual(result['checks'][card['check_index']], card['action'])
        inventory = next(card for card in cards if card['rule'] == 'drought-water-inventory')
        self.assertIn('does not measure supply', inventory['why'])
        stress = next(card for card in cards if card['rule'] == 'drought-stress-monitoring')
        self.assertIn('do not confirm drought', stress['why'])
        plan = next(card for card in cards if card['rule'] == 'drought-contingency-plan')
        self.assertIn('does not prescribe irrigation amounts', plan['why'])

    def test_drought_prompts_are_limited_to_soil_cover_pathway(self):
        for approach in ['rainwater', 'water-log']:
            rules = [card['rule'] for card in generate(approach, climate='dry', water='low')['guidance']['cards']]
            self.assertNotIn('drought-water-inventory', rules)
            self.assertNotIn('drought-stress-monitoring', rules)
            self.assertNotIn('drought-contingency-plan', rules)

    def test_flood_preparedness_prompts_are_present_and_cautious(self):
        for approach in ['garden-mulch', 'rainwater']:
            result = generate(approach, drainage='poor', climate='wet', budget='low')
            cards = result['guidance']['cards']
            rules = [card['rule'] for card in cards]
            self.assertIn('flood-exposure-observation', rules)
            self.assertIn('flood-warning-action-plan', rules)
            self.assertIn('flood-protect-assets', rules)
            self.assertIn('flood-drainage-neighbour-check', rules)
            self.assertTrue(any('Flood exposure' in gap for gap in result['guidance']['gaps']))
            for card in cards:
                self.assertLessEqual(len(card['action']), 240)
                self.assertEqual(result['checks'][card['check_index']], card['action'])
            warning = next(card for card in cards if card['rule'] == 'flood-warning-action-plan')
            self.assertIn('does not issue official flood alerts', warning['why'])
            exposure = next(card for card in cards if card['rule'] == 'flood-exposure-observation')
            self.assertIn('do not calculate flood probability', exposure['why'])

    def test_flood_prompts_do_not_appear_for_water_log(self):
        rules = [card['rule'] for card in generate('water-log', climate='wet')['guidance']['cards']]
        self.assertFalse(any(rule.startswith('flood-') for rule in rules))

    def test_crop_selection_prompts_cover_named_and_unknown_crop_without_scoring(self):
        result = generate('garden-mulch', crop='tomato', climate='seasonal', soil='loam', drainage='good', water='medium', country='Nigeria', region='Benue')
        cards = result['guidance']['cards']
        rules = [card['rule'] for card in cards]
        self.assertIn('crop-variety-local-check', rules)
        self.assertIn('crop-season-fit', rules)
        self.assertIn('crop-site-requirements', rules)
        self.assertFalse(result['guidance']['maize'])
        self.assertNotIn('suitability_score', result['guidance'])
        for card in cards:
            self.assertLessEqual(len(card['action']), 240)
            self.assertEqual(result['checks'][card['check_index']], card['action'])
        variety = next(card for card in cards if card['rule'] == 'crop-variety-local-check')
        self.assertIn('seed quality', variety['why'])
        site = next(card for card in cards if card['rule'] == 'crop-site-requirements')
        self.assertIn('does not assess soil depth', site['why'])

        unknown = generate('garden-mulch', crop='', country='Nigeria', region='Benue')
        unknown_rules = [card['rule'] for card in unknown['guidance']['cards']]
        self.assertIn('crop-identification-first', unknown_rules)
        self.assertNotIn('crop-variety-local-check', unknown_rules)

    def test_crop_selection_prompts_are_not_limited_to_one_approach(self):
        for approach in ['garden-mulch', 'rainwater', 'water-log']:
            rules = [card['rule'] for card in generate(approach, crop='beans')['guidance']['cards']]
            self.assertIn('crop-variety-local-check', rules)
            self.assertIn('crop-season-fit', rules)
            self.assertIn('crop-site-requirements', rules)

    def test_water_conservation_prompts_cover_each_supported_approach(self):
        expected = {
            'garden-mulch': {'water-use-baseline', 'water-loss-check', 'water-application-review'},
            'rainwater': {'water-use-baseline', 'water-loss-check', 'water-storage-safety'},
            'water-log': {'water-use-baseline', 'water-loss-check', 'water-record-consistency'},
        }
        for approach, required in expected.items():
            result = generate(approach, water='low', measurement='unknown', maintenance='available')
            cards = result['guidance']['cards']
            rules = {card['rule'] for card in cards}
            self.assertTrue(required.issubset(rules))
            for card in cards:
                self.assertLessEqual(len(card['action']), 240)
                self.assertEqual(result['checks'][card['check_index']], card['action'])
        storage = next(card for card in generate('rainwater')['guidance']['cards'] if card['rule'] == 'water-storage-safety')
        self.assertIn('cannot confirm water is safe', storage['why'])
        application = next(card for card in generate('garden-mulch')['guidance']['cards'] if card['rule'] == 'water-application-review')
        self.assertIn('does not set irrigation amounts', application['why'])
        tracking = next(card for card in generate('water-log')['guidance']['cards'] if card['rule'] == 'water-record-consistency')
        self.assertIn('do not establish the cause', tracking['why'])

    def test_climate_resilient_farming_prompts_are_practical_and_bounded(self):
        expected = {
            'crop-diversity-review', 'crop-rotation-record', 'intercropping-local-check',
            'agroforestry-site-review', 'ipm-field-monitoring', 'ipm-safe-response',
            'climate-risk-season-review',
        }
        for approach in ['garden-mulch']:
            result = generate(approach, crop='maize', growth='vegetative', water='medium')
            cards = result['guidance']['cards']
            rules = {card['rule'] for card in cards}
            self.assertTrue(expected.issubset(rules))
            for card in cards:
                self.assertLessEqual(len(card['action']), 240)
                self.assertEqual(result['checks'][card['check_index']], card['action'])
        for approach in ['rainwater', 'water-log']:
            rules = {card['rule'] for card in generate(approach)['guidance']['cards']}
            self.assertTrue(expected.isdisjoint(rules))
        result = generate('garden-mulch')
        cards = {card['rule']: card for card in result['guidance']['cards']}
        self.assertIn('locally suitable', cards['crop-rotation-record']['action'])
        self.assertIn('does not generate a rotation schedule', cards['crop-rotation-record']['why'])
        self.assertIn('does not identify pests or diseases', cards['ipm-field-monitoring']['why'])
        self.assertIn('Follow product labels and local law', cards['ipm-safe-response']['action'])
        self.assertIn('does not select tree species', cards['agroforestry-site-review']['why'])
        for rule in expected:
            self.assertTrue(cards[rule]['source']['url'].startswith('https://www.fao.org/'))

    def test_weather_optional_no_drought_or_forecast_inference(self):
        snapshot = dict(location=dict(label='Test town'), retrieved_at='2026-10-19T12:00:00Z',
                        days=[dict(date=f'2026-10-{i}',precipitation=0) for i in range(18,22)])
        self.assertNotIn('weather-context', [c['rule'] for c in generate()['guidance']['cards']])
        result = generate(weather=snapshot)
        card = next(c for c in result['guidance']['cards'] if c['rule']=='weather-context')
        self.assertIn('do not establish drought', card['action'])
        snapshot['days'][2]['precipitation'] = 4
        wet = generate(weather=snapshot)
        self.assertIn('even when rain is forecast', next(c for c in wet['guidance']['cards'] if c['rule']=='weather-context')['action'])
        self.assertEqual(card['weather_basis']['dates'], ['2026-10-19','2026-10-20','2026-10-21'])

    def test_all_suggestions_have_valid_check_indices_and_bounded_actions(self):
        for approach in ['garden-mulch','rainwater','water-log']:
            result = generate(approach, crop='maize',soil='clay',growth='grain filling',water='low',budget='low',maintenance='unavailable',use='food crops')
            base = assess(approach, answers(crop='maize',soil='clay',growth='grain filling',water='low',budget='low',maintenance='unavailable',use='food crops'))
            self.assertEqual(result['checks'][:len(base['checks'])],base['checks'])
            for card in result['guidance']['cards']:
                self.assertEqual(result['checks'][card['check_index']], card['action'])
                self.assertLessEqual(len(card['action']),240)
                self.assertTrue(card['why'])
        self.assertIn('rainwater-quality', [c['rule'] for c in generate('rainwater',use='food crops')['guidance']['cards']])


class GuidanceFlowTests(unittest.TestCase):
    setUp = DraftTests.setUp
    tearDown = DraftTests.tearDown

    def test_saved_guidance_to_task_to_observation(self):
        self.client.post('/drafts/new',data=self.data)
        values = answers(crop='maize',growth='flowering',soil='sandy',water='low',approach='garden-mulch',csrf_token=self.token)
        saved = self.client.post('/drafts/1/assess',data=values)
        self.assertEqual(saved.status_code,302)
        self.assertIn(b'Suggested next steps for your conditions',self.client.get(saved.location).data)
        connection = database()
        try:
            row = connection.execute('SELECT * FROM assessments WHERE id=1').fetchone()
            result = json.loads(row['result'])
            self.assertEqual(row['rule_version'],'preliminary-3-explained')
        finally: connection.close()
        card = next(c for c in result['guidance']['cards'] if c['rule']=='maize-sensitive-stage')
        task_path = '/drafts/1/assessments/1/tasks/' + str(card['check_index'])
        for _ in range(2):
            self.assertEqual(self.client.post(task_path,data=dict(csrf_token=self.token,title=card['action'])).status_code,302)
        self.client.post('/drafts/1/tasks/1',data=dict(csrf_token=self.token,intent='complete'))
        observation = dict(csrf_token=self.token,source_task_id='1',entry_date='2026-01-01',entry_type='observation',observation='Asked local adviser; checking crop stage next.')
        self.assertEqual(self.client.post('/drafts/1/progress',data=observation).status_code,302)
        self.assertIn(b'Asked local adviser',self.client.get('/drafts/1/history').data)
        with patch('guidance.SOURCES', {}):
            self.assertIn(b'FAO: Water shortages',self.client.get(saved.location).data)
        self.assertEqual(app.test_client().get(saved.location).status_code,302)

    def test_legacy_snapshot_remains_readable_and_not_recomputed(self):
        self.client.post('/drafts/new',data=self.data)
        result = assess('garden-mulch', answers())
        connection = database()
        try:
            with connection:
                connection.execute('INSERT INTO assessments(user_id,project_id,approach,inputs,result,rule_version) VALUES (1,1,?,?,?,?)',
                                   ('garden-mulch', json.dumps(answers()), json.dumps(result),'preliminary-2-weather'))
        finally: connection.close()
        page = self.client.get('/assessments/1')
        self.assertEqual(page.status_code,200)
        self.assertNotIn(b'Suggested next steps for your conditions',page.data)
        self.assertIn(b'preliminary-2-weather',page.data)

    def test_weather_failure_still_saves_explained_guidance(self):
        from weather import WeatherUnavailable
        self.client.post('/drafts/new',data=self.data)
        with self.client.session_transaction() as session:
            session['weather_locations']=[dict(id='1', label='Town', latitude=0,longitude=0)]
        with patch('app.forecast',side_effect=WeatherUnavailable('Weather service unavailable.')):
            saved=self.client.post('/drafts/1/assess',data=answers(csrf_token=self.token,approach='garden-mulch',crop='maize',growth='flowering',weather_location='1'))
        self.assertEqual(saved.status_code,302)
        self.assertIn(b'No weather snapshot: no weather-based suggestion',self.client.get(saved.location).data)


del DraftTests
