from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('netbox_routing', '0040_ospfinterface_cost'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='staticroute',
            name='metric_gte_lte',
        ),
        migrations.RenameField(
            model_name='staticroute',
            old_name='metric',
            new_name='distance',
        ),
        migrations.AlterModelOptions(
            name='staticroute',
            options={'ordering': ['vrf', 'prefix', 'distance', 'pk']},
        ),
        migrations.AlterField(
            model_name='staticroute',
            name='distance',
            field=models.PositiveSmallIntegerField(blank=True, default=1, verbose_name='Distance'),
        ),
        migrations.AddConstraint(
            model_name='staticroute',
            constraint=models.CheckConstraint(
                condition=models.Q(models.Q(('distance__lte', 255), ('distance__gte', 0))),
                name='distance_gte_lte',
            ),
        ),
    ]
