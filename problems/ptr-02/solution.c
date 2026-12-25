#include <stdio.h>

void charge(int *battery, int add) {
    *battery += add;
    if (*battery > 100) {
        *battery = 100;
    }
}

int main(void) {
    int battery, add;
    scanf("%d %d", &battery, &add);
    charge(&battery, add);
    printf("%d\n", battery);
    return 0;
}
