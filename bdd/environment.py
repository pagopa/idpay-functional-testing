from conf.configuration import secrets
from conf.configuration import settings
from conf.initiative_config import INITIATIVE_CONFIGS
from util.transaction_utilities import cleanup_reward_batches_and_related_transactions
from util.utility import create_initiative_and_update_conf
from util.utility import delete_new_initiatives_after_test


def select_initiative():
    """Resolve the initiative supplied by the execution input."""
    configured_initiative = (settings.get("FEATURE_INITIATIVE", "") or "").strip()
    if configured_initiative not in INITIATIVE_CONFIGS:
        raise ValueError(
            f"Unknown or missing initiative '{configured_initiative}'; expected one of: "
            + ", ".join(sorted(INITIATIVE_CONFIGS))
        )
    return configured_initiative


def before_all(context):
    """Initialize initiatives' IDs map
    """
    secrets['newly_created'] = set()
    if 'organization_id' not in secrets and 'selfcare_info' in secrets:
        secrets['organization_id'] = secrets['selfcare_info']['test_institution']['orgId']


def before_feature(context, feature):
    """Create the feature's initiative if it has not been yet created for this run
    """
    if 'merchant_blacklist' in feature.tags:
        if not context.config.userdata.getbool('run_merchant_blacklist'):
            feature.skip('Requires dedicated Merchant blacklist fixtures; enable with -D run_merchant_blacklist=true')
        return
    context.reward_batches_to_cleanup = set()
    context.feature_initiative_names = set()

    # Bonus tags filter features; execution inputs select the Bonus to provision.
    if not secrets.get('initiatives'):
        secrets['initiatives'] = {}
    initiative_names = set(feature.tags).difference(INITIATIVE_CONFIGS)
    if set(feature.tags).intersection(INITIATIVE_CONFIGS):
        initiative_names.add(select_initiative())
    for curr_initiative_name in initiative_names:
        if curr_initiative_name in settings.initiatives:
            context.feature_initiative_names.add(curr_initiative_name)
            if curr_initiative_name not in secrets['initiatives']:
                secrets['initiatives'][curr_initiative_name] = {}
                create_initiative_and_update_conf(initiative_name=curr_initiative_name)


def before_scenario(context, scenario):
    """Select scenario configuration without mutating the shared defaults."""
    if 'merchant_blacklist' in scenario.effective_tags:
        return
    initiative_name = select_initiative()
    context.initiative_config = INITIATIVE_CONFIGS[initiative_name].copy()
    context.product_gtin = context.initiative_config["product_gtin"]

    context.initiative_id = secrets.get("initiatives", {}).get(
        context.initiative_config["initiative_id"], {}
    ).get("id", context.initiative_config["initiative_id"])

    if 'rdb' in scenario.effective_tags and not context.config.dry_run:
        from util.rdb_cleanup import start
        start(context)

def after_scenario(context, scenario):
    if 'rdb' in scenario.effective_tags and not context.config.dry_run:
        from util.rdb_cleanup import finish_scenario
        finish_scenario()


def after_all(context):
    """Delete each initiative created during the run
    """
    from util.rdb_cleanup import finish
    try:
        finish()
    finally:
        delete_new_initiatives_after_test()

def after_feature(context, feature):
    """Preserve run-created initiatives when the feature fails.
    """
    if 'merchant_blacklist' in feature.tags:
        return
    if settings.KEEP_INITIATIVES_AFTER_FAILED_TEST:
        if any(scenario.status == 'failed' for scenario in feature.scenarios):
            for curr_initiative_name in context.feature_initiative_names:
                # Preserve only initiatives created in this run from the final cleanup.
                initiative_id = secrets.get('initiatives', {}).get(curr_initiative_name, {}).get('id')
                if initiative_id in secrets['newly_created']:
                    print(f'Tengo {curr_initiative_name}')
                    secrets['newly_created'].remove(initiative_id)
    if settings.REWARD_BATCH_CLEANUP and 'reward_batch' in feature.tags:
        for initiative_id, merchant_id, reward_batch_id in context.reward_batches_to_cleanup:
            print(
                'Cleaning up reward batch and related transactions for '
                f"reward_batch_id={reward_batch_id}, initiative_id={initiative_id}, "
                f"merchant_id={merchant_id}"
            )
            cleanup_reward_batches_and_related_transactions(
                merchant_id=merchant_id,
                initiative_id=initiative_id,
                reward_batch_id=reward_batch_id,
            )
