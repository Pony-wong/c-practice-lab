#include <stdio.h>

int main(void) {
    int a = 17, b = 5;
    printf("%d %d\n", a / b, a % b);
    printf("%.1f\n", a / b * 1.0);
    printf("%.1f\n", 1.0 * a / b);
    return 0;
}
