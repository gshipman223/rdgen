import base64
import json
import os
import tempfile
from unittest import mock

import pyzipper
from django.conf import settings
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from .api_views import validate_generate_params
from .advanced_keys import ADVANCED_KEYS
from .forms import GenerateForm
from .views import get_full_url, _norm_hex_color


class ThemeColorValidationTests(SimpleTestCase):
    base = {
        'platform': 'windows',
        'version': '1.5.3',
        'exename': 'client',
        'direction': 'both',
        'installation': 'installationY',
        'settings': 'settingsY',
        'theme': 'system',
        'themeDorO': 'default',
        'passApproveMode': 'password-click',
        'permissionsType': 'custom',
    }

    def _form(self, **overrides):
        data = dict(self.base)
        data.update(overrides)
        return GenerateForm(data)

    def test_theme_colors_accept_hash_or_bare_hex(self):
        form = self._form(themeColor='ff8800', themeSurfaceLight='#FFF6E9')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['themeColor'], '#FF8800')
        self.assertEqual(form.cleaned_data['themeSurfaceLight'], '#FFF6E9')

    def test_blank_theme_color_means_stock(self):
        form = self._form(themeColor='', themeSurfaceDark='   ')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['themeColor'], '')
        self.assertEqual(form.cleaned_data['themeSurfaceDark'], '')

    def test_bad_theme_color_is_rejected(self):
        for value in ('red', '#ff880', '#gg8800', '#ff8800ff'):
            with self.subTest(value=value):
                form = self._form(themeColor=value)
                self.assertFalse(form.is_valid())
                self.assertIn('themeColor', form.errors)

    def test_api_normalizes_theme_colors(self):
        data = dict(self.base)
        data.update({
            'themeColor': 'ff8800',
            'themeSurfaceLight': '#FFF6E9',
            'themeSurfaceDark': '',
            'themeMeColor': '#00AA66',
        })
        cleaned, errors = validate_generate_params(data)
        self.assertEqual(errors, {})
        self.assertEqual(cleaned['themeColor'], '#FF8800')
        self.assertEqual(cleaned['themeSurfaceLight'], '#FFF6E9')
        self.assertEqual(cleaned['themeSurfaceDark'], '')
        self.assertEqual(cleaned['themeMeColor'], '#00AA66')

    def test_api_rejects_bad_theme_color(self):
        data = dict(self.base)
        data['themeMeColor'] = 'green'
        _, errors = validate_generate_params(data)
        self.assertIn('themeMeColor', errors)

    def test_norm_hex_color(self):
        self.assertEqual(_norm_hex_color('ff8800'), '#FF8800')
        self.assertEqual(_norm_hex_color('#ff8800'), '#FF8800')
        self.assertEqual(_norm_hex_color(''), '')
        self.assertEqual(_norm_hex_color('nope'), '')

    def test_verification_method_defaults_to_both(self):
        form = self._form()
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['verificationMethod'], 'use-both-passwords')

    def test_verification_method_accepts_one_time(self):
        form = self._form(verificationMethod='use-temporary-password')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data['verificationMethod'], 'use-temporary-password')

    def test_api_verification_method_defaults_to_both(self):
        cleaned, errors = validate_generate_params(dict(self.base))
        self.assertEqual(errors, {})
        self.assertEqual(cleaned['verificationMethod'], 'use-both-passwords')


class GetFullUrlTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get('/', HTTP_HOST='127.0.0.1:8000')

    @override_settings(GENURL='', PROTOCOL='https')
    def test_uses_request_host_without_genurl(self):
        self.assertEqual(get_full_url(self.request), 'https://127.0.0.1:8000')

    @override_settings(GENURL='https://rdgen.example.com:4433/', PROTOCOL='https')
    def test_uses_genurl(self):
        self.assertEqual(get_full_url(self.request), 'https://rdgen.example.com:4433')

    @override_settings(GENURL='rdgen.example.com:8000', PROTOCOL='http')
    def test_adds_protocol_to_genurl_without_one(self):
        self.assertEqual(get_full_url(self.request), 'http://rdgen.example.com:8000')


@override_settings(GENURL='https://rdgen.example.com', PROTOCOL='https')
class GeneratorViewTests(TestCase):
    def setUp(self):
        cwd = os.getcwd()
        tmp = tempfile.TemporaryDirectory()
        os.chdir(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, cwd)

    def test_workflow_downloads_zip_from_genurl(self):
        github = mock.Mock(status_code=200)
        github.json.return_value = {'workflow_run_id': 1, 'html_url': ''}
        with mock.patch('rdgenerator.views.requests.post', return_value=github) as post:
            self.client.post('/generator', {
                'platform': 'windows',
                'version': '1.5.3',
                'exename': 'client',
                'direction': 'both',
                'installation': 'installationY',
                'settings': 'settingsY',
                'theme': 'system',
                'themeDorO': 'default',
                'passApproveMode': 'password-click',
                'permissionsType': 'custom',
            }, HTTP_HOST='127.0.0.1')

        post.assert_called_once()
        zip_url = json.loads(post.call_args.kwargs['json']['inputs']['zip_url'])
        self.assertEqual(zip_url['url'], 'https://rdgen.example.com')

        # The generated custom_.txt must hide RustDesk's "Powered by" link
        # through the built-in option, not by rewriting the translation.
        zip_path = os.path.join('temp_zips', zip_url['file'])
        with pyzipper.AESZipFile(zip_path) as zf:
            zf.setpassword(settings.ZIP_PASSWORD.encode())
            secrets = json.loads(zf.read('secrets.json'))
        custom = json.loads(base64.b64decode(secrets['custom']))
        self.assertEqual(custom['override-settings']['hide-powered-by-me'], 'Y')
        self.assertEqual(
            custom['default-settings']['verification-method'],
            'use-both-passwords')


class AdvancedKeysCatalogTests(SimpleTestCase):
    def test_catalog_entries_are_complete_and_unique(self):
        keys = [item['key'] for item in ADVANCED_KEYS]
        self.assertEqual(len(keys), len(set(keys)), 'duplicate advanced settings key')
        for item in ADVANCED_KEYS:
            for field in ('group', 'key', 'values', 'default', 'sample', 'hint'):
                self.assertIn(field, item, f'{item.get("key", "?")} is missing {field}')
            self.assertNotIn('=', item['key'], 'key must be a bare option name')

    def test_owned_sections_match_the_form(self):
        sections = {'General', 'Security', 'Permissions', 'Visual', 'Other'}
        for item in ADVANCED_KEYS:
            if item.get('owned'):
                self.assertIn(item['owned'], sections, item['key'])


GIA_KEY = '1COVLENeDfUCLyUsJAW/9C1LKpoRhhwT8OMk5L29ydA='


class GiaMgmtInputsTests(SimpleTestCase):
    """rdgenerator/gia_mgmt.py: extra workflow inputs for source tree + agent."""

    def _inputs(self, **params):
        from .gia_mgmt import workflow_inputs
        params.setdefault('platform', 'windows')
        return workflow_inputs(params)

    def test_stock_run_adds_nothing(self):
        self.assertEqual(self._inputs(), {})
        self.assertEqual(self._inputs(giaMgmt=False, sourceRepo='', sourceRef=''), {})

    @override_settings(GIA_MGMT_PUBKEY=GIA_KEY, GIA_MGMT_SOURCE_REPO='gshipman223/rustdesk',
                       GIA_MGMT_SOURCE_REF='gia-mgmt')
    def test_agent_defaults_to_fork_and_server_key(self):
        self.assertEqual(self._inputs(giaMgmt=True, platform='macos'), {
            'source_repo': 'gshipman223/rustdesk', 'source_ref': 'gia-mgmt',
            'gia_mgmt': 'true', 'gia_mgmt_pubkey': GIA_KEY})

    def test_explicit_source_without_agent(self):
        self.assertEqual(self._inputs(sourceRepo='me/rustdesk', sourceRef='v1'),
                         {'source_repo': 'me/rustdesk', 'source_ref': 'v1'})

    def test_rejects_bad_values(self):
        for bad in ({'giaMgmt': True, 'giaMgmtPubkey': 'abc'},
                    {'giaMgmt': True, 'giaMgmtPubkey': base64.b64encode(b'x' * 31).decode()},
                    {'sourceRepo': 'not a repo'},
                    {'sourceRef': '-x'},
                    {'sourceRef': 'a..b'},
                    {'giaMgmt': True, 'platform': 'android'},
                    {'giaMgmt': True, 'platform': 'windows-x86'}):
            with self.assertRaises(ValueError, msg=bad):
                self._inputs(**bad)

    def test_selfhosted_windows_rejected(self):
        from .gia_mgmt import workflow_inputs
        with self.assertRaises(ValueError):
            workflow_inputs({'platform': 'windows', 'giaMgmt': True}, selfhosted=True)

    def test_form_and_api_validate(self):
        form = GenerateForm(dict(ThemeColorValidationTests.base, giaMgmt='on', giaMgmtPubkey='nope'))
        self.assertFalse(form.is_valid())
        self.assertTrue(form.non_field_errors())
        form = GenerateForm(dict(ThemeColorValidationTests.base, giaMgmt='on', giaMgmtPubkey=GIA_KEY))
        self.assertTrue(form.is_valid(), form.errors)
        _, errors = validate_generate_params(dict(ThemeColorValidationTests.base, giaMgmt=True,
                                                  platform='android'))
        self.assertIn('giaMgmt', errors)
        cleaned, errors = validate_generate_params(dict(ThemeColorValidationTests.base, giaMgmt=True,
                                                        giaMgmtPubkey=GIA_KEY))
        self.assertEqual(errors, {})
        self.assertTrue(cleaned['giaMgmt'])


class GiaMgmtDispatchTests(TestCase):
    def setUp(self):
        cwd = os.getcwd()
        tmp = tempfile.TemporaryDirectory()
        os.chdir(tmp.name)
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, cwd)

    def _dispatch(self, **extra):
        github = mock.Mock(status_code=200)
        github.json.return_value = {'workflow_run_id': 1, 'html_url': ''}
        data = dict(ThemeColorValidationTests.base, **extra)
        with mock.patch('rdgenerator.views.requests.post', return_value=github) as post:
            self.client.post('/generator', data, HTTP_HOST='127.0.0.1')
        post.assert_called_once()
        return post.call_args

    def test_stock_payload_unchanged(self):
        call = self._dispatch()
        self.assertEqual(set(call.kwargs['json']['inputs']), {'version', 'app_version', 'zip_url'})

    @override_settings(GIA_MGMT_PUBKEY=GIA_KEY)
    def test_agent_payload(self):
        call = self._dispatch(platform='macos', giaMgmt='on')
        self.assertTrue(call.args[0].endswith('/generator-macos.yml/dispatches'))
        inputs = call.kwargs['json']['inputs']
        self.assertEqual(inputs['gia_mgmt'], 'true')
        self.assertEqual(inputs['gia_mgmt_pubkey'], GIA_KEY)
        self.assertEqual(inputs['source_repo'], 'gshipman223/rustdesk')
        self.assertEqual(inputs['source_ref'], 'gia-mgmt')
